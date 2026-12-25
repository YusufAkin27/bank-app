#include "AI/BSCreatureAIController.h"

#include "AI/BSCreatureCharacter.h"
#include "AI/BSNoiseSystem.h"
#include "AI/BSPatrolPoint.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/CapsuleComponent.h"
#include "Core/Logic/NoiseModel.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Horror/BSHorrorDirector.h"
#include "Horror/BSSceneIndex.h"
#include "Interaction/BSDoorActor.h"
#include "Interaction/BSHidingSpot.h"
#include "NavigationPath.h"
#include "NavigationSystem.h"
#include "Navigation/PathFollowingComponent.h"
#include "Perception/AIPerceptionComponent.h"
#include "Perception/AIPerceptionTypes.h"
#include "Perception/AISense.h"
#include "Perception/AISense_Sight.h"
#include "Perception/AISenseConfig_Sight.h"
#include "Player/BSFlashlightComponent.h"
#include "Player/BSPlayerCharacter.h"
#include "TimerManager.h"

using BSLogic::ECreature;
using BSLogic::ECreatureFlavor;

namespace
{
	constexpr float GSightRadius = 2600.f;
	constexpr float GWindUpSeconds = 0.6f;
	constexpr float GAttackSeconds = 1.9f;
	/** Distance at which a strike starts, and at which it still lands. Stepping back in time dodges it. */
	constexpr float GReachStart = 135.f;
	constexpr float GReachHit = 165.f;
	constexpr float GStrikeDamage = 55.f;
	constexpr float GInspectLookSeconds = 1.7f;
	constexpr float GInspectSeconds = 3.2f;
	/** The same moments of the clip that looks under a bed. */
	constexpr float GUnderBedLookSeconds = 2.6f;
	constexpr float GUnderBedSeconds = 6.f;
	constexpr float GDoorTimeout = 3.5f;
	/** Open_Door: the handle goes down, and the leaf has followed the hand. */
	constexpr float GDoorHandleSeconds = 1.5f;
	constexpr float GDoorPassSeconds = 2.9f;
	/** Where it stops for that: with the radius of the sweep and the braking about 86 cm before the leaf, as in the clip. */
	constexpr float GDoorReach = 72.f;
	/** How often it goes down on hands and feet to stalk. */
	constexpr float GCrawlChance = 0.35f;
	constexpr float GSpotRadius = 900.f;

	EBSCreatureState ToState(ECreature State) { return static_cast<EBSCreatureState>(static_cast<uint8>(State)); }
	ECreature ToLogic(EBSCreatureState State) { return static_cast<ECreature>(static_cast<int>(State)); }

	static_assert(static_cast<int>(ECreature::Idle) == static_cast<int>(EBSCreatureState::Idle));
	static_assert(static_cast<int>(ECreature::Chase) == static_cast<int>(EBSCreatureState::Chase));
	static_assert(static_cast<int>(ECreature::InspectHidingSpot) == static_cast<int>(EBSCreatureState::InspectHidingSpot));
	static_assert(static_cast<int>(ECreature::Disappear) == static_cast<int>(EBSCreatureState::Disappear));

	float Rand01() { return FMath::FRand(); }
}

ABSCreatureAIController::ABSCreatureAIController()
{
	PrimaryActorTick.bCanEverTick = true; // AAIController: control rotation while moving.

	Senses = CreateDefaultSubobject<UAIPerceptionComponent>(TEXT("Senses"));
	SightConfig = CreateDefaultSubobject<UAISenseConfig_Sight>(TEXT("SightConfig"));
	SightConfig->SightRadius = GSightRadius;
	SightConfig->LoseSightRadius = GSightRadius + 300.f;
	SightConfig->PeripheralVisionAngleDegrees = 62.f;
	SightConfig->SetMaxAge(1.f);
	SightConfig->DetectionByAffiliation.bDetectEnemies = true;
	SightConfig->DetectionByAffiliation.bDetectFriendlies = true;
	SightConfig->DetectionByAffiliation.bDetectNeutrals = true;
	Senses->ConfigureSense(*SightConfig);
	Senses->SetDominantSense(UAISense_Sight::StaticClass());
	SetPerceptionComponent(*Senses);
}

// ------------------------------------------------------------------------------------------- lifecycle

void ABSCreatureAIController::OnPossess(APawn* InPawn)
{
	Super::OnPossess(InPawn);
	Senses->OnTargetPerceptionUpdated.AddUniqueDynamic(this, &ABSCreatureAIController::HandlePerception);
	if (UBSNoiseSystem* Noise = GetWorld()->GetSubsystem<UBSNoiseSystem>())
	{
		Noise->OnNoise.AddUniqueDynamic(this, &ABSCreatureAIController::HandleNoise);
	}
	const ABSCreatureCharacter* Creature = Cast<ABSCreatureCharacter>(InPawn);
	if (Creature && !Creature->bStartHidden)
	{
		Brain.Wake(ECreature::Patrol);
		Published = EBSCreatureState::Patrol;
	}
	LastThink = Now();
	ScheduleThink(0.5f);
}

void ABSCreatureAIController::OnUnPossess()
{
	GetWorldTimerManager().ClearTimer(ThinkTimer);
	Senses->OnTargetPerceptionUpdated.RemoveDynamic(this, &ABSCreatureAIController::HandlePerception);
	if (UBSNoiseSystem* Noise = GetWorld() ? GetWorld()->GetSubsystem<UBSNoiseSystem>() : nullptr)
	{
		Noise->OnNoise.RemoveDynamic(this, &ABSCreatureAIController::HandleNoise);
	}
	Super::OnUnPossess();
}

ABSPlayerCharacter* ABSCreatureAIController::GetPlayer() const { return UBSSceneIndex::GetPlayer(this); }
ABSCreatureCharacter* ABSCreatureAIController::GetCreature() const { return Cast<ABSCreatureCharacter>(GetPawn()); }
float ABSCreatureAIController::Now() const { return GetWorld() ? static_cast<float>(GetWorld()->GetTimeSeconds()) : 0.f; }
EBSCreatureState ABSCreatureAIController::GetState() const { return Published; }

bool ABSCreatureAIController::IsHunting() const
{
	return Published == EBSCreatureState::Chase || Published == EBSCreatureState::Attack || Published == EBSCreatureState::InspectHidingSpot;
}

void ABSCreatureAIController::ScheduleThink(float Delay)
{
	GetWorldTimerManager().SetTimer(ThinkTimer, this, &ABSCreatureAIController::Think, FMath::Max(0.02f, Delay), false);
}

float ABSCreatureAIController::ThinkInterval() const
{
	const ABSCreatureCharacter* Creature = GetCreature();
	const ABSPlayerCharacter* Player = GetPlayer();
	if (!Creature || !Player || !Creature->IsPresent())
	{
		return 0.5f;
	}
	if (IsHunting())
	{
		return 0.08f;
	}
	const double Distance = FVector::Dist(Creature->GetActorLocation(), Player->GetActorLocation());
	return Distance < 1500.0 ? 0.1f : (Distance < 3000.0 ? 0.2f : 0.4f);
}

// ------------------------------------------------------------------------------------------- commands

void ABSCreatureAIController::SetHold(bool bHold, FName Reason)
{
	if (bHold)
	{
		Holds.Add(Reason);
		Halt();
	}
	else
	{
		Holds.Remove(Reason);
	}
}

void ABSCreatureAIController::SetState(EBSCreatureState NewState)
{
	const ECreature Old = Brain.GetState();
	if (Old == ECreature::Disappear && NewState != EBSCreatureState::Disappear)
	{
		Brain.Wake(ToLogic(NewState));
	}
	else
	{
		Brain.ForceState(ToLogic(NewState));
	}
	ApplyState(Old, Brain.GetState());
}

void ABSCreatureAIController::ForceChase(AActor* Target)
{
	if (!Target)
	{
		return;
	}
	LastKnown = Target->GetActorLocation();
	LastSeenVelocity = Target->GetVelocity();
	LastSeenTime = Now();
	Aggression = FMath::Max(Aggression, 0.8f);
	const ECreature Old = Brain.GetState();
	Brain.ForceState(ECreature::Chase);
	ApplyState(Old, ECreature::Chase);
	ScheduleThink(0.05f);
}

void ABSCreatureAIController::ForceDisappear()
{
	const ABSCreatureCharacter* Creature = GetCreature();
	const ECreature Old = Brain.GetState();
	const ECreature Next = Creature && Creature->IsVisibleToPlayer() ? ECreature::Retreat : ECreature::Disappear;
	Brain.ForceState(Next);
	ApplyState(Old, Next);
}

void ABSCreatureAIController::NotifyPlayerHid(ABSHidingSpot* Spot)
{
	const ABSCreatureCharacter* Creature = GetCreature();
	if (!Spot || !Creature || !Creature->IsPresent() || Holds.Num() > 0)
	{
		return;
	}
	// Seen means: in sight within the last second, i.e. the creature watched the door close.
	if (Now() - LastSeenTime <= 1.f)
	{
		SeenHideSpot = Spot;
		SeenHideTime = Now();
		LastKnown = Spot->GetInspectTransform().GetLocation();
		Brain.NotifySawHide();
	}
}

bool ABSCreatureAIController::EmergeAt(const FTransform& Floor, EBSCreatureState InitialState)
{
	ABSCreatureCharacter* Creature = GetCreature();
	if (!Creature || !Creature->Emerge(Floor))
	{
		return false;
	}
	const ECreature Old = Brain.GetState();
	Brain.Wake(ToLogic(InitialState));
	bSightStimulus = false;
	LastSeenTime = LastNoiseTime = -1000.f;
	PatrolIndex = INDEX_NONE;
	ApplyState(Old, Brain.GetState());
	ScheduleThink(0.1f);
	return true;
}

bool ABSCreatureAIController::EmergeSomewhereUnseen(EBSCreatureState InitialState)
{
	const ABSPlayerCharacter* Player = GetPlayer();
	FVector Floor;
	if (!Player || !FindUnseenPoint(Player->GetActorLocation(), 1200.f, 3000.f, Floor))
	{
		return false;
	}
	const FRotator Facing(0.0, (Player->GetActorLocation() - Floor).Rotation().Yaw, 0.0);
	return EmergeAt(FTransform(Facing, Floor), InitialState);
}

// ------------------------------------------------------------------------------------------- senses

void ABSCreatureAIController::HandlePerception(AActor* Actor, FAIStimulus Stimulus)
{
	if (Cast<ABSPlayerCharacter>(Actor) && Stimulus.Type == UAISense::GetSenseID<UAISense_Sight>())
	{
		bSightStimulus = Stimulus.WasSuccessfullySensed();
	}
}

void ABSCreatureAIController::HandleNoise(const FBSNoiseEvent& Noise)
{
	const ABSCreatureCharacter* Creature = GetCreature();
	const UBSNoiseSystem* System = GetWorld()->GetSubsystem<UBSNoiseSystem>();
	if (!Creature || !System || !Creature->IsPresent() || Holds.Num() > 0 || Noise.Source.Get() == Creature)
	{
		return;
	}
	const FVector Ears = Creature->GetPawnViewLocation();
	// The door it is opening itself.
	if (Noise.Source.IsValid() && Noise.Source->IsA<ABSDoorActor>() && FVector::DistSquared(Noise.Location, Ears) < FMath::Square(260.0))
	{
		return;
	}
	const float Perceived = System->GetPerceivedLoudness(Noise, Ears, Creature);
	if (Perceived < 0.04f)
	{
		return;
	}
	const float Suspicion = BSLogic::NoiseModel::SuspicionGain(static_cast<BSLogic::ENoiseKind>(Noise.Type), Perceived);
	const float Distance = static_cast<float>(FVector::Dist(Noise.Location, Ears));
	const float Error = BSLogic::NoiseModel::LocalisationError(Perceived, Distance);
	const FVector2D Offset = FMath::RandPointInCircle(Error);
	const FVector Heard = Noise.Location + FVector(Offset.X, Offset.Y, 0.0);

	// A louder or later noise replaces the lead; while the player is in sight, sounds elsewhere are ignored.
	if (Now() - LastSeenTime > 1.5f && (Suspicion >= NewNoiseSuspicion || !bNewNoise))
	{
		LastKnown = Heard;
	}
	LastNoise = Heard;
	LastNoiseTime = Now();
	NewNoiseSuspicion = FMath::Max(NewNoiseSuspicion, Suspicion);
	bNewNoise = true;
}

bool ABSCreatureAIController::HasClearView(const ABSPlayerCharacter& Player) const
{
	const ABSCreatureCharacter* Creature = GetCreature();
	FCollisionQueryParams Params(SCENE_QUERY_STAT(BSCreatureSight), false);
	Params.AddIgnoredActor(Creature);
	Params.AddIgnoredActor(&Player);
	// The locker it has just torn open does not protect anybody.
	Params.AddIgnoredActor(OpenedSpot.Get());
	const FVector From = Creature->GetFeetLocation() + FVector(0.0, 0.0, 195.0);
	const FVector Head = Player.GetPawnViewLocation();
	const FVector Chest = Player.GetActorLocation();
	return !GetWorld()->LineTraceTestByChannel(From, Head, ECC_Visibility, Params)
		|| !GetWorld()->LineTraceTestByChannel(From, Chest, ECC_Visibility, Params);
}

float ABSCreatureAIController::ComputeSightQuality(const ABSPlayerCharacter& Player, float Distance) const
{
	float Quality = 1.f;
	if (Player.IsCrouchedQuiet()) Quality *= 0.6f;
	if (Player.IsInDarkness()) Quality *= 0.5f;
	// A lit flashlight gives its owner away.
	if (Player.GetFlashlight() && Player.GetFlashlight()->IsOn()) Quality *= 1.35f;
	if (Player.IsRunning()) Quality *= 1.2f;
	// Point blank nothing helps.
	return Distance < 250.f ? 1.f : FMath::Clamp(Quality, 0.15f, 1.f);
}

bool ABSCreatureAIController::IsInReach(const ABSPlayerCharacter& Player) const
{
	const ABSCreatureCharacter* Creature = GetCreature();
	const FVector Delta = Player.GetActorLocation() - Creature->GetActorLocation();
	return Delta.SizeSquared2D() < FMath::Square(GReachStart) && FMath::Abs(Delta.Z) < 130.0;
}

BSLogic::BrainSenses ABSCreatureAIController::GatherSenses(float Dt)
{
	BSLogic::BrainSenses In;
	In.Dt = Dt;
	In.Aggression = Aggression;
	ABSCreatureCharacter* Creature = GetCreature();
	const ABSPlayerCharacter* Player = GetPlayer();
	In.bHold = Holds.Num() > 0 || !Player || Player->GetHealth() <= 0.f;

	if (Player && bSightStimulus && !Player->IsHidden_BS() && HasClearView(*Player))
	{
		In.bSeesPlayer = true;
		In.SeenDistance = static_cast<float>(FVector::Dist(Creature->GetActorLocation(), Player->GetActorLocation()));
		In.SightQuality = ComputeSightQuality(*Player, In.SeenDistance);
		In.bAttackInReach = IsInReach(*Player);
		// The only place where the player's position enters the memory.
		LastKnown = Player->GetActorLocation();
		LastSeenVelocity = Player->GetVelocity();
		LastSeenTime = Now();
	}
	In.bHeard = bNewNoise;
	In.HeardSuspicion = NewNoiseSuspicion;
	bNewNoise = false;
	NewNoiseSuspicion = 0.f;

	In.bVisibleToPlayer = Creature->IsVisibleToPlayer();
	if (Player && Player->GetFlashlight() && In.bVisibleToPlayer)
	{
		In.bFlashlightOnMe = Player->GetFlashlight()->IsOn() && Player->GetFlashlight()->IsIlluminating(Creature);
	}
	In.bArrived = bArrived || !bHasGoal;
	In.bPathFailed = bPathFailed;
	In.bAttackFinished = Brain.GetState() == ECreature::Attack && Brain.GetStateSeconds() >= GAttackSeconds && Creature->GetAction() != EBSCreatureAnim::Grab;
	In.bSpotChosen = ChosenSpot.IsValid();
	In.bInspectionFinished = bInspectionFinished;
	return In;
}

// ------------------------------------------------------------------------------------------- thinking

void ABSCreatureAIController::Think()
{
	const float Time = Now();
	const float Dt = FMath::Clamp(Time - LastThink, 0.01f, 0.6f);
	LastThink = Time;
	ABSCreatureCharacter* Creature = GetCreature();
	if (Creature && Creature->IsPresent() && !Creature->IsPosed())
	{
		const BSLogic::BrainSenses In = GatherSenses(Dt);
		const ECreature Old = Brain.GetState();
		const ECreature New = Brain.Update(In, Rand01);
		if (New != Old)
		{
			ApplyState(Old, New);
		}
		if (!In.bHold && Brain.GetState() != ECreature::Disappear)
		{
			RunState(Brain.GetState(), Dt);
			UpdateDoors(Dt);
			UpdateStuck(Dt);
		}
	}
	ScheduleThink(ThinkInterval());
}

void ABSCreatureAIController::ApplyState(ECreature OldState, ECreature NewState)
{
	EnterState(NewState);
	const EBSCreatureState Old = Published;
	Published = ToState(NewState);
	if (Old != Published || OldState != NewState)
	{
		OnStateChanged.Broadcast(Old, Published);
		if (UBSHorrorDirector* Director = GetWorld()->GetSubsystem<UBSHorrorDirector>())
		{
			Director->NotifyCreatureState(Old, Published);
		}
	}
}

void ABSCreatureAIController::EnterState(ECreature NewState)
{
	ABSCreatureCharacter* Creature = GetCreature();
	if (!Creature)
	{
		return;
	}
	Halt();
	PauseLeft = 0.f;
	WaitingDoor = nullptr;
	DoorWait = 0.f;
	StuckSeconds = 0.f;
	bListenAtDoor = false;
	bReached = false;
	bListened = false;
	StuckAnchor = Creature->GetActorLocation();
	const bool bWasLow = Creature->IsLow();
	if (!Creature->IsPosed())
	{
		Creature->SetAnimOverride(EBSCreatureAnim::Auto);
		Creature->StopAction();
		Creature->SetLow(false);
	}
	Creature->ClearHeadLook();
	if (NewState != ECreature::InspectHidingSpot)
	{
		ChosenSpot = nullptr;
	}
	bInspectionFinished = false;
	InspectSeconds = 0.f;
	if (NewState != ECreature::Attack)
	{
		OpenedSpot = nullptr;
	}
	// The hurried states rise in the first stride instead.
	if (bWasLow && (NewState == ECreature::Idle || NewState == ECreature::Patrol || NewState == ECreature::Observe || NewState == ECreature::Search))
	{
		PauseLeft = Creature->PlayAction(EBSCreatureAnim::StandUp);
	}

	switch (NewState)
	{
	case ECreature::Patrol:
		Creature->SetGait(Brain.GetFlavor() == ECreatureFlavor::WalkPast ? EBSCreatureGait::Slow : EBSCreatureGait::Walk);
		break;
	case ECreature::Observe:
		FaceLocation(LastKnown);
		break;
	case ECreature::Investigate:
		Creature->SetGait(Brain.GetSuspicion() > 0.6f ? EBSCreatureGait::Fast : EBSCreatureGait::Walk);
		GoTo(LastKnown, 90.f);
		break;
	case ECreature::Stalk:
		Creature->SetGait(EBSCreatureGait::Slow);
		if (FMath::FRand() < GCrawlChance && Creature->SetLow(true))
		{
			PauseLeft = Creature->GetClipSeconds(EBSCreatureAnim::Crouch);
		}
		else
		{
			GoToCover();
		}
		break;
	case ECreature::Search:
		Creature->SetGait(EBSCreatureGait::Walk);
		SearchVisited = 0;
		Inspections = 0;
		RolledSpots.Reset();
		Creature->PlayVoice(TEXT("Wit_Joint"));
		break;
	case ECreature::Chase:
		Creature->SetGait(EBSCreatureGait::Run);
		Creature->PlayVoice(TEXT("Wit_Alert"));
		break;
	case ECreature::Attack:
		bStrikeResolved = false;
		FaceLocation(LastKnown);
		// Out of a hiding place he is pulled, not struck.
		if (OpenedSpot.IsValid())
		{
			Creature->PlayAction(EBSCreatureAnim::Grab);
		}
		Creature->PlayVoice(TEXT("Wit_Attack"));
		break;
	case ECreature::InspectHidingSpot:
		Creature->SetGait(EBSCreatureGait::Slow);
		if (ChosenSpot.IsValid())
		{
			++Inspections;
			GoTo(ChosenSpot->GetInspectTransform().GetLocation(), 35.f);
		}
		break;
	case ECreature::Retreat:
		Creature->SetGait(EBSCreatureGait::Fast);
		// Watched: it first withdraws backwards, facing the one who looks.
		PauseLeft = !bWasLow && Creature->IsVisibleToPlayer() ? Creature->PlayAction(EBSCreatureAnim::Disappear) : 0.f;
		if (PauseLeft <= 0.f)
		{
			LeaveScene();
		}
		break;
	case ECreature::Disappear:
		if (!Creature->IsPosed())
		{
			Creature->SetPresenceMode(EBSCreaturePresence::Hidden);
		}
		bSightStimulus = false;
		break;
	default:
		break;
	}
}

void ABSCreatureAIController::LeaveScene()
{
	const ABSCreatureCharacter* Creature = GetCreature();
	FVector Away;
	UBSSceneIndex* Index = UBSSceneIndex::Get(this);
	bool bGoing = false;
	// Prefer the exits the level designer has marked.
	TArray<AActor*> Exits = Index ? Index->FindAll(TEXT("Mark_Retreat")) : TArray<AActor*>();
	Exits.Sort([Here = Creature->GetActorLocation()](const AActor& A, const AActor& B)
	{
		return FVector::DistSquared(A.GetActorLocation(), Here) < FVector::DistSquared(B.GetActorLocation(), Here);
	});
	for (const AActor* Exit : Exits)
	{
		if (!UBSSceneIndex::IsFigureVisibleToPlayer(GetWorld(), Exit->GetActorLocation(), ABSCreatureCharacter::BodyHeight, Creature)
			&& GoTo(Exit->GetActorLocation(), 80.f))
		{
			bGoing = true;
			break;
		}
	}
	if (!bGoing && FindUnseenPoint(Creature->GetActorLocation(), 400.f, 2500.f, Away))
	{
		GoTo(Away, 80.f);
	}
}

void ABSCreatureAIController::GoToCover()
{
	FVector Cover;
	if (FindUnseenPoint(LastKnown, 500.f, 1100.f, Cover))
	{
		GoTo(Cover, 60.f);
	}
}

void ABSCreatureAIController::RunState(ECreature State, float Dt)
{
	ABSCreatureCharacter* Creature = GetCreature();
	switch (State)
	{
	case ECreature::Idle:
		if (Brain.GetFlavor() == ECreatureFlavor::ListenStill && LastNoiseTime > 0.f && Now() - LastNoiseTime < 12.f)
		{
			Creature->SetHeadLook(LastNoise);
			if (ListenedToNoise != LastNoiseTime && !Creature->IsActing())
			{
				ListenedToNoise = LastNoiseTime;
				Creature->PlayAction(EBSCreatureAnim::Listen);
			}
		}
		break;
	case ECreature::Patrol:
		RunPatrol(Dt);
		break;
	case ECreature::Observe:
		Creature->SetHeadLook(LastKnown);
		FaceLocation(LastKnown);
		if (!bReached && !Creature->IsActing() && FVector::DistSquared2D(LastKnown, Creature->GetActorLocation()) < FMath::Square(320.0))
		{
			bReached = true;
			Creature->PlayAction(EBSCreatureAnim::Reach);
		}
		break;
	case ECreature::Investigate:
		// The lead may have been refreshed by a newer noise.
		if (!bArrived && !bPathFailed && FVector::DistSquared2D(Goal, LastKnown) > FMath::Square(150.0))
		{
			GoTo(LastKnown, 90.f);
		}
		Creature->SetHeadLook(LastKnown);
		if (bArrived && !bListened)
		{
			bListened = true;
			Creature->PlayAction(EBSCreatureAnim::Listen);
		}
		break;
	case ECreature::Stalk:
		RunStalk(Dt);
		break;
	case ECreature::Search:
		RunSearch(Dt);
		break;
	case ECreature::Chase:
		RunChase();
		break;
	case ECreature::Attack:
		RunAttack();
		break;
	case ECreature::InspectHidingSpot:
		RunInspect(Dt);
		break;
	case ECreature::Retreat:
		if (PauseLeft > 0.f)
		{
			PauseLeft -= Dt;
			if (PauseLeft <= 0.f)
			{
				LeaveScene();
			}
			break;
		}
		if (bPathFailed || (!bHasGoal && Brain.GetStateSeconds() > 1.f))
		{
			FVector Away;
			if (FindUnseenPoint(Creature->GetActorLocation(), 300.f, 2500.f, Away))
			{
				GoTo(Away, 80.f);
			}
		}
		break;
	default:
		break;
	}
}

void ABSCreatureAIController::RunStalk(float Dt)
{
	GetCreature()->SetHeadLook(LastKnown);
	if (PauseLeft > 0.f)
	{
		// Going down first.
		PauseLeft -= Dt;
		if (PauseLeft <= 0.f)
		{
			GoToCover();
		}
		return;
	}
	if (bArrived || bPathFailed)
	{
		FaceLocation(LastKnown);
	}
}

void ABSCreatureAIController::RunPatrol(float Dt)
{
	ABSCreatureCharacter* Creature = GetCreature();
	if (PauseLeft > 0.f)
	{
		PauseLeft -= Dt;
		return;
	}
	if (bHasGoal && !bArrived && !bPathFailed)
	{
		return;
	}
	if (bListenAtDoor)
	{
		// It reached the door it chose: a while of breathing, then on.
		bListenAtDoor = false;
		PauseLeft = bArrived ? FMath::Max(FMath::FRandRange(4.f, 8.f), Creature->PlayAction(EBSCreatureAnim::Listen)) : 0.5f;
		return;
	}
	const TArray<ABSPatrolPoint*> Route = ABSPatrolPoint::GetRoute(GetWorld(), Creature->Route);
	if (Route.IsEmpty())
	{
		// No route: drift between reachable places near the current one.
		FNavLocation Random;
		const UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
		if (Nav && Nav->GetRandomReachablePointInRadius(Creature->GetFeetLocation(), 1200.f, Random))
		{
			GoTo(Random.Location, 80.f);
		}
		PauseLeft = FMath::FRandRange(1.f, 3.f);
		return;
	}
	if (PatrolIndex == INDEX_NONE)
	{
		// Start at the nearest point.
		double Best = TNumericLimits<double>::Max();
		for (int32 Index = 0; Index < Route.Num(); ++Index)
		{
			const double Distance = FVector::DistSquared(Route[Index]->GetActorLocation(), Creature->GetActorLocation());
			if (Distance < Best)
			{
				Best = Distance;
				PatrolIndex = Index;
			}
		}
	}
	else
	{
		// Sometimes it turns around, so that the route cannot be timed.
		if (FMath::FRand() < 0.2f)
		{
			PatrolDirection = -PatrolDirection;
		}
		PatrolIndex = (PatrolIndex + PatrolDirection + Route.Num()) % Route.Num();
		PauseLeft = FMath::FRandRange(0.8f, 3.5f);
	}
	const FVector Next = Route[PatrolIndex]->GetActorLocation();

	if (Brain.GetFlavor() == ECreatureFlavor::WaitAtDoor && FMath::FRand() < 0.5f)
	{
		// Stand in front of a door on the way and listen; it does not know whether anybody is inside.
		for (TActorIterator<ABSDoorActor> It(GetWorld()); It; ++It)
		{
			if (!It->IsOpen() && FVector::DistSquared2D(It->GetActorLocation(), Next) < FMath::Square(500.0))
			{
				const FVector Side = It->GetActorRightVector();
				const double Sign = FVector::DotProduct(Creature->GetActorLocation() - It->GetActorLocation(), Side) >= 0.0 ? 1.0 : -1.0;
				if (GoTo(It->GetActorLocation() + It->GetActorForwardVector() * 50.0 + Side * Sign * 90.0, 40.f))
				{
					Creature->SetHeadLook(It->GetActorLocation() + FVector(0.0, 0.0, 120.0));
					PauseLeft = 0.f;
					bListenAtDoor = true;
					return;
				}
			}
		}
	}
	Creature->ClearHeadLook();
	if (!GoTo(Next, 60.f))
	{
		PauseLeft = 2.f;
	}
}

bool ABSCreatureAIController::NextSearchPoint(FVector& OutPoint)
{
	if (ScriptedSearchIndex < ScriptedSearch.Num())
	{
		OutPoint = ScriptedSearch[ScriptedSearchIndex++];
		return true;
	}
	const UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	FNavLocation Random;
	// First the lead itself, then ever wider around it.
	if (SearchVisited == 0)
	{
		OutPoint = LastKnown;
		return true;
	}
	if (Nav && Nav->GetRandomReachablePointInRadius(LastKnown, 250.f + 180.f * static_cast<float>(SearchVisited), Random))
	{
		OutPoint = Random.Location;
		return true;
	}
	return false;
}

void ABSCreatureAIController::RunSearch(float Dt)
{
	ABSCreatureCharacter* Creature = GetCreature();
	if (PauseLeft > 0.f)
	{
		PauseLeft -= Dt;
		if (PauseLeft <= 0.f && SearchVisited > 0)
		{
			RollHidingSpots();
		}
		return;
	}
	if (bHasGoal && !bArrived && !bPathFailed)
	{
		return;
	}
	if (bHasGoal)
	{
		// Arrived: stand, listen, sway the head.
		bHasGoal = false;
		++SearchVisited;
		constexpr EBSCreatureAnim Looks[] = { EBSCreatureAnim::Listen, EBSCreatureAnim::LookDown, EBSCreatureAnim::LookUp };
		PauseLeft = FMath::FRand() < 0.6f ? Creature->PlayAction(Looks[FMath::RandRange(0, 2)]) : 0.f;
		if (PauseLeft > 0.f)
		{
			return;
		}
		PauseLeft = FMath::FRandRange(1.4f, 3.f);
		const FVector2D Look = FMath::RandPointInCircle(400.f);
		Creature->SetHeadLook(Creature->GetActorLocation() + FVector(Look.X, Look.Y, 40.0));
		return;
	}
	FVector Next;
	if (NextSearchPoint(Next))
	{
		Creature->ClearHeadLook();
		GoTo(Next, 70.f);
	}
	else
	{
		PauseLeft = 2.f;
		++SearchVisited;
	}
}

void ABSCreatureAIController::RollHidingSpots()
{
	if (ChosenSpot.IsValid())
	{
		return;
	}
	const FVector Here = GetCreature()->GetActorLocation();
	for (TActorIterator<ABSHidingSpot> It(GetWorld()); It; ++It)
	{
		ABSHidingSpot* Spot = *It;
		const FVector Place = Spot->GetInspectTransform().GetLocation();
		if (RolledSpots.Contains(Spot) || FVector::DistSquared(Place, Here) > FMath::Square(static_cast<double>(GSpotRadius)))
		{
			continue;
		}
		// One roll per spot and search. Whether the spot is occupied is not looked at.
		RolledSpots.Add(Spot);
		BSLogic::HidingEvidence Evidence;
		Evidence.bSawEnter = Brain.SawHide() && SeenHideSpot.Get() == Spot;
		Evidence.SecondsSinceSawEnter = Now() - SeenHideTime;
		Evidence.bHeardNoise = LastNoiseTime > 0.f;
		Evidence.NoiseDistanceCm = static_cast<float>(FVector::Dist(LastNoise, Place));
		Evidence.SecondsSinceNoise = Now() - LastNoiseTime;
		Evidence.bHasLastKnown = Brain.HasLead();
		Evidence.LastKnownDistanceCm = static_cast<float>(FVector::Dist(LastKnown, Place));
		Evidence.SecondsSinceLastKnown = Now() - FMath::Max(LastSeenTime, LastNoiseTime);
		Evidence.InspectionsThisSearch = Inspections;
		Evidence.bMercy = bMercy;
		if (FMath::FRand() < BSLogic::CreatureBrain::InspectProbability(Evidence))
		{
			ChosenSpot = Spot;
			return;
		}
	}
}

void ABSCreatureAIController::RunChase()
{
	const float SinceSeen = Now() - LastSeenTime;
	ABSCreatureCharacter* Creature = GetCreature();
	if (Brain.SawHide() && SeenHideSpot.IsValid() && !ChosenSpot.IsValid() && !RolledSpots.Contains(SeenHideSpot))
	{
		RolledSpots.Reset();
		RolledSpots.Add(SeenHideSpot);
		BSLogic::HidingEvidence Evidence;
		Evidence.bSawEnter = true;
		Evidence.SecondsSinceSawEnter = Now() - SeenHideTime;
		if (FMath::FRand() < BSLogic::CreatureBrain::InspectProbability(Evidence))
		{
			ChosenSpot = SeenHideSpot;
			return;
		}
	}
	// While in sight: straight at it. Just lost: it runs on in the direction it last saw, then only to the last known place.
	FVector Target = LastKnown;
	if (SinceSeen > 0.05f && SinceSeen < 0.8f)
	{
		Target += FVector(LastSeenVelocity.X, LastSeenVelocity.Y, 0.0) * SinceSeen;
	}
	Creature->SetHeadLook(LastKnown);
	const bool bMoved = FVector::DistSquared2D(Goal, Target) > FMath::Square(70.0);
	if (!bHasGoal || (bMoved && !(bArrived && SinceSeen > 1.f)))
	{
		if (!GoTo(Target, SinceSeen < 0.3f ? 30.f : 90.f))
		{
			bPathFailed = SinceSeen > 0.3f;
		}
	}
}

void ABSCreatureAIController::RunAttack()
{
	if (bStrikeResolved)
	{
		return;
	}
	const float Time = Brain.GetStateSeconds();
	ABSCreatureCharacter* Creature = GetCreature();
	ABSPlayerCharacter* Player = GetPlayer();
	if (Time < GWindUpSeconds * 0.6f)
	{
		// Follows the target only in the first part of the swing.
		FaceLocation(LastKnown);
		return;
	}
	if (Time < GWindUpSeconds)
	{
		return;
	}
	bStrikeResolved = true;
	if (!Player || Player->IsHidden_BS() || Player->GetHealth() <= 0.f)
	{
		return;
	}
	const FVector Delta = Player->GetActorLocation() - Creature->GetActorLocation();
	const bool bNear = Delta.SizeSquared2D() < FMath::Square(GReachHit) && FMath::Abs(Delta.Z) < 130.0;
	const bool bInFront = FVector::DotProduct(Delta.GetSafeNormal2D(), Creature->GetActorForwardVector()) > 0.35;
	if (bNear && bInFront && HasClearView(*Player))
	{
		Player->ApplyCreatureHit(GStrikeDamage, Creature);
		if (Player->GetHealth() <= 0.f && Creature->GetAction() != EBSCreatureAnim::Grab)
		{
			Creature->PlayAction(EBSCreatureAnim::Grab);
		}
	}
}

void ABSCreatureAIController::RunInspect(float Dt)
{
	ABSCreatureCharacter* Creature = GetCreature();
	if (!ChosenSpot.IsValid())
	{
		bInspectionFinished = true;
		return;
	}
	if (bHasGoal && !bArrived && !bPathFailed)
	{
		return;
	}
	const bool bUnderBed = ChosenSpot->HidingType == EBSHidingType::UnderBed && Creature->HasClip(EBSCreatureAnim::SearchUnderBed);
	const float LookSeconds = bUnderBed ? GUnderBedLookSeconds : GInspectLookSeconds;
	if (InspectSeconds <= 0.f)
	{
		Halt();
		Creature->SetAnimOverride(bUnderBed ? EBSCreatureAnim::SearchUnderBed : EBSCreatureAnim::InspectLocker);
		Creature->PlayVoice(TEXT("Wit_Joint"));
	}
	const float Before = InspectSeconds;
	InspectSeconds += Dt;
	FaceLocation(ChosenSpot->GetActorLocation());
	if (Before < LookSeconds && InspectSeconds >= LookSeconds)
	{
		// Now it looks inside; this is the first moment it learns whether somebody is there.
		ABSPlayerCharacter* Player = GetPlayer();
		const bool bClose = FVector::DistSquared2D(Creature->GetActorLocation(), ChosenSpot->GetInspectTransform().GetLocation()) < FMath::Square(160.0);
		if (bClose && Player && ChosenSpot->IsOccupied() && Player->GetHidingSpot() == ChosenSpot.Get())
		{
			ChosenSpot->ForceOpen();
			OpenedSpot = ChosenSpot;
			Player->ExitHiding();
			LastKnown = Player->GetActorLocation();
			LastSeenTime = Now();
			const ECreature Old = Brain.GetState();
			Brain.ForceState(ECreature::Attack);
			ApplyState(Old, ECreature::Attack);
			return;
		}
	}
	if (InspectSeconds >= (bUnderBed ? GUnderBedSeconds : GInspectSeconds))
	{
		Creature->SetAnimOverride(EBSCreatureAnim::Auto);
		bInspectionFinished = true;
	}
}

// ------------------------------------------------------------------------------------------- movement

bool ABSCreatureAIController::GoTo(const FVector& Floor, float AcceptRadius)
{
	UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	FNavLocation Projected;
	FVector Destination = Floor;
	if (Nav && Nav->ProjectPointToNavigation(Floor, Projected, FVector(150.0, 150.0, 250.0)))
	{
		Destination = Projected.Location;
	}
	bSideStep = false;
	const EPathFollowingRequestResult::Type Result = MoveToLocation(Destination, AcceptRadius, true, true, true, false, nullptr, true);
	// Set after the request: replacing a running move reports the old one as finished first.
	Goal = Floor;
	bHasGoal = true;
	bArrived = false;
	bPathFailed = false;
	bSideStep = false;
	if (Result == EPathFollowingRequestResult::Failed)
	{
		bPathFailed = true;
		return false;
	}
	if (Result == EPathFollowingRequestResult::AlreadyAtGoal)
	{
		bArrived = true;
	}
	return true;
}

void ABSCreatureAIController::Halt()
{
	bHasGoal = false;
	bArrived = false;
	bPathFailed = false;
	if (GetPathFollowingComponent() && GetMoveStatus() != EPathFollowingStatus::Idle)
	{
		StopMovement();
	}
}

void ABSCreatureAIController::OnMoveCompleted(FAIRequestID RequestID, const FPathFollowingResult& Result)
{
	Super::OnMoveCompleted(RequestID, Result);
	if (bSideStep)
	{
		// The side step of UpdateStuck ended; it says nothing about the real goal, which UpdateStuck requests again.
		bSideStep = false;
		return;
	}
	if (Result.IsSuccess())
	{
		bArrived = true;
	}
	else if (Result.Code == EPathFollowingResult::Blocked || Result.Code == EPathFollowingResult::OffPath)
	{
		bPathFailed = true;
	}
	// Aborted: a newer request or Halt() has already set the flags.
}

void ABSCreatureAIController::FaceLocation(const FVector& Location)
{
	ABSCreatureCharacter* Creature = GetCreature();
	const FVector Delta = Location - Creature->GetActorLocation();
	if (Delta.SizeSquared2D() < 100.0 || Creature->GetVelocity().SizeSquared2D() > 400.0)
	{
		return;
	}
	const bool bAttacking = Brain.GetState() == ECreature::Attack;
	if (!bAttacking && Creature->GetAnimOverride() == EBSCreatureAnim::Auto)
	{
		// A clip that is running owns the body; a wide turn is a clip of its own.
		if (Creature->IsActing() || Creature->TurnTo(static_cast<float>(Delta.Rotation().Yaw)))
		{
			return;
		}
	}
	// Called every think; the turn is slow and even.
	const float Dt = ThinkInterval();
	const float Speed = bAttacking ? 420.f : 95.f;
	FRotator Rotation = Creature->GetActorRotation();
	const double Step = static_cast<double>(Speed * Dt);
	Rotation.Yaw += FMath::Clamp(FMath::FindDeltaAngleDegrees(Rotation.Yaw, Delta.Rotation().Yaw), -Step, Step);
	Creature->SetActorRotation(Rotation);
}

void ABSCreatureAIController::UpdateDoors(float Dt)
{
	ABSCreatureCharacter* Creature = GetCreature();
	for (auto It = BlockedDoors.CreateIterator(); It; ++It)
	{
		It.Value() -= Dt;
		if (It.Value() <= 0.f || !It.Key().IsValid())
		{
			It.RemoveCurrent();
		}
	}
	if (WaitingDoor.IsValid())
	{
		if (WaitingDoor->GetOpenAngle() > 60.f && (!Creature->IsActing() || DoorWait >= GDoorPassSeconds))
		{
			WaitingDoor = nullptr;
			GoTo(Goal, 80.f);
			return;
		}
		DoorWait += Dt;
		bool bRefused = DoorWait > DoorHandleTime + GDoorTimeout;
		if (!bDoorAsked && DoorWait >= DoorHandleTime)
		{
			bDoorAsked = true;
			// The door rattles its own handle when it refuses.
			bRefused = !WaitingDoor->AIRequestOpen();
		}
		if (bRefused)
		{
			// Locked or jammed: give up on it for a while.
			BlockedDoors.Add(WaitingDoor, 20.f);
			WaitingDoor = nullptr;
			Creature->StopAction();
			StopMovement();
			bPathFailed = true;
		}
		return;
	}
	if (!bHasGoal || bArrived)
	{
		return;
	}
	const FVector Forward = (Creature->GetVelocity().SizeSquared2D() > 100.0 ? Creature->GetVelocity() : Creature->GetActorForwardVector() * 100.0).GetSafeNormal2D();
	const FVector From = Creature->GetActorLocation();
	const bool bRunning = Brain.GetState() == ECreature::Chase;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(BSCreatureDoor), false);
	Params.AddIgnoredActor(Creature);
	TArray<FHitResult> Hits;
	GetWorld()->SweepMultiByChannel(Hits, From, From + Forward * (bRunning ? 220.0 : 130.0), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(26.f), Params);
	for (const FHitResult& Hit : Hits)
	{
		ABSDoorActor* Door = Cast<ABSDoorActor>(Hit.GetActor());
		if (!Door || Door->GetOpenAngle() > 60.f || BlockedDoors.Contains(Door))
		{
			continue;
		}
		// In a hurry or on the floor it just pushes through.
		const bool bByHand = !bRunning && !Creature->IsLow() && Creature->HasClip(EBSCreatureAnim::OpenDoor);
		if (bByHand && Hit.Distance > GDoorReach)
		{
			// Walks up to the handle first.
			continue;
		}
		DoorWait = 0.f;
		bDoorAsked = !bByHand || Creature->PlayAction(EBSCreatureAnim::OpenDoor) <= 0.f;
		DoorHandleTime = bDoorAsked ? 0.f : GDoorHandleSeconds;
		if (!bDoorAsked)
		{
			// Stands at the leaf; GoTo continues when it is open.
			StopMovement();
			WaitingDoor = Door;
		}
		else if (Door->AIRequestOpen())
		{
			WaitingDoor = Door;
		}
		else
		{
			// The door rattles its own handle when it refuses.
			BlockedDoors.Add(Door, 20.f);
			StopMovement();
			bPathFailed = true;
		}
		return;
	}
}

void ABSCreatureAIController::UpdateStuck(float Dt)
{
	const ABSCreatureCharacter* Creature = GetCreature();
	if (!bHasGoal || bArrived || bPathFailed || WaitingDoor.IsValid() || PauseLeft > 0.f)
	{
		StuckSeconds = 0.f;
		StuckAnchor = Creature->GetActorLocation();
		return;
	}
	if (FVector::DistSquared(Creature->GetActorLocation(), StuckAnchor) > FMath::Square(25.0))
	{
		StuckAnchor = Creature->GetActorLocation();
		StuckSeconds = 0.f;
		return;
	}
	const float Before = StuckSeconds;
	StuckSeconds += Dt;
	if (Before < 1.2f && StuckSeconds >= 1.2f)
	{
		// First a small side step, then the same goal again.
		const UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
		FNavLocation Side;
		if (Nav && Nav->GetRandomReachablePointInRadius(Creature->GetFeetLocation(), 140.f, Side))
		{
			// The request replaces the running one, whose completion callback fires inside the call.
			MoveToLocation(Side.Location, 15.f);
			bSideStep = true;
		}
	}
	else if (Before < 2.2f && StuckSeconds >= 2.2f)
	{
		const FVector Wanted = Goal;
		const float Elapsed = StuckSeconds;
		GoTo(Wanted, 100.f);
		StuckSeconds = Elapsed;
	}
	else if (StuckSeconds >= 4.5f)
	{
		StopMovement();
		bPathFailed = true;
		StuckSeconds = 0.f;
	}
}

bool ABSCreatureAIController::FindUnseenPoint(const FVector& Around, float MinRadius, float MaxRadius, FVector& OutFloor) const
{
	const ABSCreatureCharacter* Creature = GetCreature();
	const UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	if (!Creature || !Nav)
	{
		return false;
	}
	const ABSPlayerCharacter* Player = GetPlayer();
	FNavLocation Origin;
	if (!Nav->ProjectPointToNavigation(Around, Origin, FVector(300.0, 300.0, 400.0)))
	{
		return false;
	}
	double BestScore = -TNumericLimits<double>::Max();
	bool bFound = false;
	// 20 samples; every test is a handful of traces and this runs only on state changes.
	for (int32 Try = 0; Try < 20; ++Try)
	{
		FNavLocation Candidate;
		if (!Nav->GetRandomReachablePointInRadius(Origin.Location, MaxRadius, Candidate))
		{
			continue;
		}
		const double FromCenter = FVector::Dist(Candidate.Location, Origin.Location);
		if (FromCenter < MinRadius
			|| UBSSceneIndex::IsFigureVisibleToPlayer(GetWorld(), Candidate.Location, ABSCreatureCharacter::BodyHeight, Creature))
		{
			continue;
		}
		// Fairness of the stage, not knowledge of the hunter: never closer than 6 m to the player.
		const double ToPlayer = Player ? FVector::Dist(Candidate.Location, Player->GetActorLocation()) : 2000.0;
		if (ToPlayer < 600.0)
		{
			continue;
		}
		const double Score = FMath::Min(ToPlayer, 2000.0) - 0.4 * FVector::Dist(Candidate.Location, Creature->GetActorLocation())
			* (Creature->IsPresent() ? 1.0 : 0.0) + FMath::FRandRange(0.0, 300.0);
		if (Score > BestScore)
		{
			BestScore = Score;
			OutFloor = Candidate.Location;
			bFound = true;
		}
	}
	return bFound;
}

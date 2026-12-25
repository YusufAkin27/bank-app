#include "Interaction/BSHidingSpot.h"

#include "AI/BSCreatureAIController.h"
#include "CollisionQueryParams.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Interaction/BSWorldHelpers.h"
#include "Player/BSPlayerCharacter.h"
#include "TimerManager.h"

namespace BSHidingTuning
{
	constexpr float DoorOpenAngle = 95.f;
	constexpr float PeekAngle = 14.f;
	/** Each of two leaves. */
	constexpr float DoublePeekAngle = 27.f;
	constexpr float BodyRadius = 34.f;
	constexpr float BodyHalfHeight = 88.f;
}

ABSHidingSpot::ABSHidingSpot()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(SceneRoot);
	MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	MeshComponent->SetupAttachment(SceneRoot);
	DoorComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Door"));
	DoorComponent->SetupAttachment(SceneRoot);
	DoorComponent->SetMobility(EComponentMobility::Movable);
	DoorComponent->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
	// A swinging locker door must not shove the player who stands in front of it.
	DoorComponent->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	DoorComponent->SetCanEverAffectNavigation(false);
	RightDoorComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("RightDoor"));
	RightDoorComponent->SetupAttachment(SceneRoot);
	RightDoorComponent->SetMobility(EComponentMobility::Movable);
	RightDoorComponent->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
	RightDoorComponent->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	RightDoorComponent->SetCanEverAffectNavigation(false);

	// Found by object type; blocks nothing, so it cannot hide the player from anyone by itself.
	UseZone = CreateDefaultSubobject<UBoxComponent>(TEXT("UseZone"));
	UseZone->SetupAttachment(SceneRoot);
	UseZone->SetCollisionObjectType(ECC_WorldDynamic);
	UseZone->SetCollisionResponseToAllChannels(ECR_Ignore);
	UseZone->SetGenerateOverlapEvents(false);
	UseZone->SetCanEverAffectNavigation(false);
}

FName ABSHidingSpot::ResolveCue(bool bOpening) const
{
	const FName Own = bOpening ? OpenCue : CloseCue;
	if (!Own.IsNone()) { return Own; }
	if (HasTwoDoors()) { return bOpening ? FName(TEXT("Door_Open")) : FName(TEXT("Door_Close")); }
	return bOpening ? FName(TEXT("Locker_Open")) : FName(TEXT("Locker_Close"));
}

FBox ABSHidingSpot::GetLocalBounds() const
{
	if (const UStaticMesh* Loaded = MeshComponent->GetStaticMesh()) { return Loaded->GetBoundingBox(); }
	switch (HidingType)
	{
	case EBSHidingType::UnderBed: return FBox(FVector(-100.0, -45.0, 0.0), FVector(100.0, 45.0, 60.0));
	case EBSHidingType::BehindDoor: return FBox(FVector(-35.0, -25.0, 0.0), FVector(35.0, 25.0, 190.0));
	default: return FBox(FVector(-30.0, -30.0, 0.0), FVector(30.0, 30.0, 190.0));
	}
}

FVector ABSHidingSpot::ResolveEye() const
{
	if (!EyeOffset.IsNearlyZero()) { return EyeOffset; }
	const FBox Box = GetLocalBounds();
	const FVector Center = Box.GetCenter();
	switch (HidingType)
	{
	case EBSHidingType::UnderBed: return FVector(Center.X, Center.Y, Box.Min.Z + 20.0);
	case EBSHidingType::BehindDoor: return FVector(Center.X, Center.Y, Box.Min.Z + 158.0);
	default:
		// Close to the slit between two doors, otherwise nothing of the room is visible.
		return FVector(Center.X, HasTwoDoors() ? FMath::Max(Box.Max.Y - 14.0, Center.Y) : Center.Y - 2.0, Box.Min.Z + 156.0);
	}
}

FVector ABSHidingSpot::ResolveExit() const
{
	if (!ExitOffset.IsNearlyZero()) { return ExitOffset; }
	const FBox Box = GetLocalBounds();
	return FVector(Box.GetCenter().X, Box.Max.Y + BSHidingTuning::BodyRadius + 14.0, Box.Min.Z);
}

FVector ABSHidingSpot::ResolvePeek() const
{
	if (!PeekOffset.IsNearlyZero()) { return PeekOffset; }
	const FBox Box = GetLocalBounds();
	switch (HidingType)
	{
	case EBSHidingType::UnderBed: return FVector(0.0, Box.GetExtent().Y + 6.0, 4.0);
	case EBSHidingType::BehindDoor: return FVector(36.0, 12.0, 0.0);
	default:
		// Two doors: straight towards the gap in the middle.
		return HasTwoDoors() ? FVector(0.0, 13.0, 0.0) : FVector(6.0, FMath::Max(Box.GetExtent().Y - 10.0, 8.0), 0.0);
	}
}

void ABSHidingSpot::ConfigureDoor()
{
	BSLogic::FDoorParams Params;
	Params.MaxTravel = BSHidingTuning::DoorOpenAngle + 10.f;
	Params.Damping = 5.f;
	DoorModel.Configure(Params);
}

void ABSHidingSpot::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(MeshComponent, Mesh);
	BSWorld::ApplyMesh(DoorComponent, DoorMesh);
	const FBox Box = GetLocalBounds();
	const FVector Hinge = DoorHinge.IsNearlyZero() ? FVector(Box.Min.X, Box.Max.Y, Box.Min.Z) : DoorHinge;
	DoorComponent->SetRelativeLocation(Hinge);
	BSWorld::ApplyMesh(RightDoorComponent, HasTwoDoors() && DoorMeshRight.IsNull() ? DoorMesh : DoorMeshRight);
	RightDoorComponent->SetVisibility(HasTwoDoors());
	RightDoorComponent->SetCollisionEnabled(HasTwoDoors() ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	RightDoorComponent->SetRelativeLocation(FVector(Box.GetCenter().X * 2.0 - Hinge.X, Hinge.Y, Hinge.Z));
	RightDoorComponent->SetRelativeScale3D(DoorMeshRight.IsNull() ? FVector(-1.0, 1.0, 1.0) : FVector::OneVector);
	UseZone->SetRelativeLocation(Box.GetCenter());
	UseZone->SetBoxExtent(Box.GetExtent() + FVector(2.0));
	UseZone->SetCollisionEnabled(MeshComponent->GetStaticMesh() ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryOnly);
	ApplyDoor();
}

void ABSHidingSpot::BeginPlay()
{
	Super::BeginPlay();
	ConfigureDoor();
}

void ABSHidingSpot::ApplyDoor()
{
	// Hinge on the left, leaf along +X: positive yaw swings it out towards +Y.
	DoorComponent->SetRelativeRotation(FRotator(0.0, DoorModel.GetTravel(), 0.0));
	RightDoorComponent->SetRelativeRotation(FRotator(0.0, -DoorModel.GetTravel(), 0.0));
}

void ABSHidingSpot::SwingDoor(float Angle, float Speed)
{
	if (HidingType != EBSHidingType::Locker || !DoorComponent->GetStaticMesh()) { return; }
	DoorModel.DriveTo(Angle, Speed);
	SetActorTickEnabled(true);
}

void ABSHidingSpot::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const BSLogic::FDoorStep Step = DoorModel.Step(DeltaSeconds);
	if (Step.bMoved) { ApplyDoor(); }
	// Two doors come to rest just ajar instead of latching.
	const bool bAjar = Step.bArrived && Occupant.IsValid() && Peek <= 0.f && DoorModel.GetTravel() < GapAngle + 0.5f && bClosing;
	if ((Step.bLatched && Step.ImpactSpeed > 40.f) || bAjar)
	{
		BSWorld::PlayCueAttached(this, ResolveCue(false), DoorComponent);
	}
	if (Step.bLatched || Step.bArrived) { bClosing = false; }
	if (!DoorModel.IsAwake()) { SetActorTickEnabled(false); }
}

void ABSHidingSpot::Enter(ABSPlayerCharacter* Player)
{
	if (!Player || Occupant.IsValid()) { return; }
	Occupant = Player;
	Peek = 0.f;
	++TimesUsed;
	if (HidingType == EBSHidingType::Locker)
	{
		BSWorld::PlayCueAttached(this, ResolveCue(true), SceneRoot);
		BSWorld::MakeNoise(this, GetActorLocation(), 0.2f, EBSNoiseType::Door, Player);
		SwingDoor(BSHidingTuning::DoorOpenAngle, 320.f);
		GetWorldTimerManager().SetTimer(DoorTimer, this, &ABSHidingSpot::CloseDoorBehindPlayer, FMath::Max(TransitionSeconds, 0.05f), false);
	}
	else
	{
		BSWorld::PlayCueAt(this, TEXT("Cloth"), GetActorLocation());
	}
	for (TActorIterator<ABSCreatureAIController> It(GetWorld()); It; ++It) { It->NotifyPlayerHid(this); }
	OnOccupiedChanged.Broadcast(this, true);
}

void ABSHidingSpot::CloseDoorBehindPlayer()
{
	bClosing = true;
	SwingDoor(HasTwoDoors() && Occupant.IsValid() ? GapAngle : 0.f, 230.f);
}

void ABSHidingSpot::Exit(ABSPlayerCharacter* Player)
{
	if (!Occupant.IsValid() || (Player && Occupant.Get() != Player)) { return; }
	Occupant = nullptr;
	Peek = 0.f;
	if (HidingType == EBSHidingType::Locker)
	{
		BSWorld::PlayCueAttached(this, ResolveCue(true), SceneRoot);
		BSWorld::MakeNoise(this, GetActorLocation(), 0.2f, EBSNoiseType::Door, Player);
		SwingDoor(BSHidingTuning::DoorOpenAngle, 260.f);
		GetWorldTimerManager().SetTimer(DoorTimer, this, &ABSHidingSpot::CloseDoorBehindPlayer, TransitionSeconds + 0.6f, false);
	}
	else
	{
		BSWorld::PlayCueAt(this, TEXT("Cloth"), GetActorLocation());
	}
	OnOccupiedChanged.Broadcast(this, false);
}

void ABSHidingSpot::ForceOpen()
{
	GetWorldTimerManager().ClearTimer(DoorTimer);
	SwingDoor(BSHidingTuning::DoorOpenAngle, 500.f);
	if (HidingType == EBSHidingType::Locker) { BSWorld::PlayCueAttached(this, TEXT("Door_Slam"), SceneRoot); }
}

void ABSHidingSpot::SetPeek(float NewPeek01)
{
	if (!Occupant.IsValid()) { return; }
	const float Clamped = FMath::Clamp(NewPeek01, 0.f, 1.f);
	if (FMath::IsNearlyEqual(Clamped, Peek)) { return; }
	Peek = Clamped;
	if (!GetWorldTimerManager().IsTimerActive(DoorTimer)) { SwingDoor(HasTwoDoors() ? FMath::Lerp(GapAngle, BSHidingTuning::DoublePeekAngle, Peek) : Peek * BSHidingTuning::PeekAngle, 40.f); }
}

FTransform ABSHidingSpot::GetHideViewTransform() const
{
	// Outward is +Y, i.e. a quarter turn from the actor's forward.
	return FTransform(FRotator(0.0, 90.0, 0.0), ResolveEye() + ResolvePeek() * Peek) * FTransform(GetActorRotation(), GetActorLocation());
}

FTransform ABSHidingSpot::GetApproachTransform() const
{
	return FTransform(FRotator(0.0, -90.0, 0.0), ResolveExit()) * FTransform(GetActorRotation(), GetActorLocation());
}

FTransform ABSHidingSpot::GetExitTransform() const
{
	const FTransform Base(GetActorRotation(), GetActorLocation());
	const FVector Front = ResolveExit();
	const FVector Candidates[] = { Front, Front + FVector(45.0, 10.0, 0.0), Front + FVector(-45.0, 10.0, 0.0), Front + FVector(0.0, 40.0, 0.0) };
	FCollisionQueryParams Params(SCENE_QUERY_STAT(BSHidingExit), false, this);
	if (const AActor* Player = Occupant.Get()) { Params.AddIgnoredActor(Player); }
	const FCollisionShape Body = FCollisionShape::MakeCapsule(BSHidingTuning::BodyRadius, BSHidingTuning::BodyHalfHeight);
	for (const FVector& Candidate : Candidates)
	{
		const FVector Floor = Base.TransformPosition(Candidate);
		if (!GetWorld()->OverlapBlockingTestByChannel(Floor + FVector(0.0, 0.0, BSHidingTuning::BodyHalfHeight + 4.0), FQuat::Identity, ECC_Pawn, Body, Params))
		{
			return FTransform(FRotator(0.0, 90.0, 0.0), Candidate) * Base;
		}
	}
	return FTransform(FRotator(0.0, 90.0, 0.0), Front) * Base;
}

FTransform ABSHidingSpot::GetInspectTransform() const
{
	return FTransform(FRotator(0.0, -90.0, 0.0), ResolveExit() + FVector(0.0, 25.0, 0.0)) * FTransform(GetActorRotation(), GetActorLocation());
}

bool ABSHidingSpot::CanInteract_Implementation(APawn* InstigatorPawn) const
{
	return InstigatorPawn && (!Occupant.IsValid() || Occupant.Get() == InstigatorPawn);
}

FName ABSHidingSpot::ResolvePromptKey(const APawn* InstigatorPawn) const
{
	return Occupant.IsValid() ? TEXT("Prompt_LeaveHiding") : TEXT("Prompt_Hide");
}

void ABSHidingSpot::BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit)
{
	ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(InstigatorPawn);
	if (!Player) { return; }
	if (Occupant.Get() == Player) { Player->ExitHiding(); }
	else { Player->EnterHiding(this); }
}

bool ABSHidingSpot::GetHandTarget_Implementation(FTransform& OutTransform) const
{
	if (HidingType != EBSHidingType::Locker) { return false; }
	const FBox Box = GetLocalBounds();
	const FVector Grip(HasTwoDoors() ? Box.GetCenter().X - 5.0 : Box.Max.X - 6.0, Box.Max.Y + 4.0, Box.Min.Z + 105.0);
	OutTransform = FTransform(FRotator(0.0, -90.0, 0.0), Grip) * FTransform(GetActorRotation(), GetActorLocation());
	return true;
}

void ABSHidingSpot::CaptureState_Implementation(FBSActorState& OutState) const
{
	BSState::SetInt(OutState, TEXT("TimesUsed"), TimesUsed);
}

void ABSHidingSpot::RestoreState_Implementation(const FBSActorState& State)
{
	TimesUsed = BSState::GetInt(State, TEXT("TimesUsed"), TimesUsed);
}

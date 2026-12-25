#include "AI/BSCreatureCharacter.h"

#include "AI/BSCreatureAIController.h"
#include "AI/BSCreatureAnimInstance.h"
#include "Audio/BSAudioSubsystem.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Horror/BSSceneIndex.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogBSCreature, Log, All);

namespace
{
	constexpr float GCapsuleRadius = 32.f;
	constexpr float GCapsuleHalfHeight = 98.f;

	UBSAudioSubsystem* GetAudio(const AActor* Actor)
	{
		const UGameInstance* GameInstance = Actor ? Actor->GetGameInstance() : nullptr;
		return GameInstance ? GameInstance->GetSubsystem<UBSAudioSubsystem>() : nullptr;
	}
}

ABSCreatureCharacter::ABSCreatureCharacter()
{
	// Only while an action plays.
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	AIControllerClass = ABSCreatureAIController::StaticClass();
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
	bUseControllerRotationYaw = false;

	GetCapsuleComponent()->InitCapsuleSize(GCapsuleRadius, GCapsuleHalfHeight);
	GetCapsuleComponent()->SetCanEverAffectNavigation(false);

	USkeletalMeshComponent* Body = GetMesh();
	Body->SetRelativeLocation(FVector(0.0, 0.0, -GCapsuleHalfHeight));
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Body->SetAnimInstanceClass(UBSCreatureAnimInstance::StaticClass());
	Body->bCastDynamicShadow = true;

	Fallback = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Fallback"));
	Fallback->SetupAttachment(GetCapsuleComponent());
	Fallback->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Fallback->SetRelativeLocation(FVector(0.0, 0.0, BodyHeight * 0.5 - GCapsuleHalfHeight));
	Fallback->SetRelativeScale3D(FVector(0.4, 0.4, BodyHeight / 100.0));
	Fallback->SetVisibility(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (Cylinder.Succeeded())
	{
		Fallback->SetStaticMesh(Cylinder.Object);
	}

	BodyMesh = TSoftObjectPtr<USkeletalMesh>(FSoftObjectPath(TEXT("/Game/BlindSpot/Characters/Witness/SK_Witness.SK_Witness")));

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->bOrientRotationToMovement = true;
	Move->RotationRate = FRotator(0.0, 260.0, 0.0);
	Move->MaxAcceleration = 700.f;
	Move->BrakingDecelerationWalking = 900.f;
	Move->MaxStepHeight = 36.f;
	Move->NavAgentProps.AgentRadius = 34.f;
	Move->NavAgentProps.AgentHeight = 196.f;
	Move->NavAgentProps.bCanCrouch = false;
	Move->bUseRVOAvoidance = false;
}

void ABSCreatureCharacter::BeginPlay()
{
	Super::BeginPlay();
	GetMesh()->SetRelativeRotation(FRotator(0.0, MeshYawOffset, 0.0));
	LoadBody();
	SetGait(EBSCreatureGait::Walk);
	OnCharacterMovementUpdated.AddDynamic(this, &ABSCreatureCharacter::HandleMoved);

	// Force the first change through.
	Presence = bStartHidden ? EBSCreaturePresence::Present : EBSCreaturePresence::Hidden;
	SetPresenceMode(bStartHidden ? EBSCreaturePresence::Hidden : EBSCreaturePresence::Present);
}

void ABSCreatureCharacter::EndPlay(const EEndPlayReason::Type Reason)
{
	StopLoops(0.f);
	GetWorldTimerManager().ClearTimer(JointTimer);
	Super::EndPlay(Reason);
}

void ABSCreatureCharacter::LoadBody()
{
	USkeletalMesh* Loaded = BodyMesh.LoadSynchronous();
	bHasBody = Loaded != nullptr;
	if (Loaded)
	{
		GetMesh()->SetSkeletalMeshAsset(Loaded);
	}
	else
	{
		UE_LOG(LogBSCreature, Warning, TEXT("SK_Witness is missing (%s); a placeholder cylinder is used."), *BodyMesh.ToString());
	}
	Fallback->SetVisibility(!bHasBody);
	GetMesh()->SetVisibility(bHasBody);
}

EBSCreatureState ABSCreatureCharacter::GetState() const
{
	const ABSCreatureAIController* Brain = GetCreatureController();
	return Brain ? Brain->GetState() : EBSCreatureState::Disappear;
}

ABSCreatureAIController* ABSCreatureCharacter::GetCreatureController() const
{
	return Cast<ABSCreatureAIController>(GetController());
}

FVector ABSCreatureCharacter::GetFeetLocation() const
{
	return GetActorLocation() - FVector(0.0, 0.0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
}

void ABSCreatureCharacter::SetPresence(bool bVisible)
{
	if (!bVisible && bPosed)
	{
		ClearPose();
		return;
	}
	SetPresenceMode(bVisible ? EBSCreaturePresence::Present : EBSCreaturePresence::Hidden);
}

void ABSCreatureCharacter::SetPresenceMode(EBSCreaturePresence Mode)
{
	if (Presence == Mode)
	{
		return;
	}
	Presence = Mode;
	StopAction();
	bLow = false;

	const bool bSolid = Mode == EBSCreaturePresence::Present;
	SetActorHiddenInGame(Mode == EBSCreaturePresence::Hidden);
	SetActorEnableCollision(bSolid);

	UPrimitiveComponent* const Bodies[] = { GetMesh(), Fallback.Get() };
	for (UPrimitiveComponent* Body : Bodies)
	{
		// VERIFY-UE58: SetVisibleInSceneCaptureOnly / SetCastHiddenShadow on UPrimitiveComponent.
		Body->SetVisibleInSceneCaptureOnly(Mode == EBSCreaturePresence::CaptureOnly);
		Body->SetHiddenInGame(Mode == EBSCreaturePresence::ShadowOnly);
		Body->SetCastHiddenShadow(Mode == EBSCreaturePresence::ShadowOnly);
		// A body that only the camera sees must not throw a shadow into the real room.
		Body->SetCastShadow(Mode != EBSCreaturePresence::CaptureOnly);
	}
	GetMesh()->SetComponentTickEnabled(Mode != EBSCreaturePresence::Hidden);

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->StopMovementImmediately();
	if (bSolid && !bPosed)
	{
		Move->SetMovementMode(MOVE_Walking);
		Move->SetComponentTickEnabled(true);
	}
	else
	{
		Move->DisableMovement();
		Move->SetComponentTickEnabled(false);
	}

	if (bSolid && !bPosed)
	{
		StartLoops();
	}
	else
	{
		StopLoops(0.8f);
	}
}

bool ABSCreatureCharacter::IsVisibleToPlayer() const
{
	if (Presence != EBSCreaturePresence::Present)
	{
		return false;
	}
	return UBSSceneIndex::IsFigureVisibleToPlayer(GetWorld(), GetFeetLocation(), BodyHeight, this);
}

void ABSCreatureCharacter::SetPosed(const FTransform& Floor, EBSCreatureAnim Anim, EBSCreaturePresence Mode)
{
	bPosed = true;
	AnimOverride = Anim;
	if (ABSCreatureAIController* Brain = GetCreatureController())
	{
		Brain->SetHold(true, TEXT("Posed"));
	}
	// Hidden first: no frame at the old place in the new mode.
	SetPresenceMode(EBSCreaturePresence::Hidden);
	MovePosed(Floor);
	SetPresenceMode(Mode);
}

void ABSCreatureCharacter::MovePosed(const FTransform& Floor)
{
	const FVector Center = Floor.GetLocation() + FVector(0.0, 0.0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	SetActorLocationAndRotation(Center, FRotator(0.0, Floor.Rotator().Yaw, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
}

void ABSCreatureCharacter::ClearPose()
{
	bPosed = false;
	AnimOverride = EBSCreatureAnim::Auto;
	bHeadLook = false;
	SetPresenceMode(EBSCreaturePresence::Hidden);
	if (ABSCreatureAIController* Brain = GetCreatureController())
	{
		Brain->SetHold(false, TEXT("Posed"));
		Brain->ForceDisappear();
	}
}

bool ABSCreatureCharacter::Emerge(const FTransform& Floor)
{
	if (Presence == EBSCreaturePresence::Present)
	{
		return false;
	}
	if (UBSSceneIndex::IsFigureVisibleToPlayer(GetWorld(), Floor.GetLocation(), BodyHeight, this))
	{
		return false;
	}
	if (bPosed)
	{
		bPosed = false;
		if (ABSCreatureAIController* Brain = GetCreatureController())
		{
			Brain->SetHold(false, TEXT("Posed"));
		}
	}
	AnimOverride = EBSCreatureAnim::Auto;
	SetPresenceMode(EBSCreaturePresence::Hidden);
	MovePosed(Floor);
	SetPresenceMode(EBSCreaturePresence::Present);
	return true;
}

UBSCreatureAnimInstance* ABSCreatureCharacter::GetClips() const
{
	return Cast<UBSCreatureAnimInstance>(GetMesh()->GetAnimInstance());
}

float ABSCreatureCharacter::GetClipSeconds(EBSCreatureAnim Anim) const
{
	const UBSCreatureAnimInstance* Clips = GetClips();
	return Clips ? Clips->GetClipSeconds(Anim) : 0.f;
}

float ABSCreatureCharacter::PlayAction(EBSCreatureAnim Anim)
{
	const float Seconds = GetClipSeconds(Anim);
	if (Seconds <= 0.f || Presence == EBSCreaturePresence::Hidden)
	{
		return 0.f;
	}
	Action = Anim;
	ActionMotion = Anim == EBSCreatureAnim::OpenDoor ? BSLogic::EActionMotion::OpenDoor
		: (Anim == EBSCreatureAnim::Disappear ? BSLogic::EActionMotion::Disappear : BSLogic::EActionMotion::None);
	ActionYaw = 0.f;
	ActionTime = 0.f;
	ActionSeconds = Seconds;
	++ActionSerial;
	SetActorTickEnabled(true);
	return Seconds;
}

void ABSCreatureCharacter::StopAction()
{
	Action = EBSCreatureAnim::Auto;
	ActionMotion = BSLogic::EActionMotion::None;
	SetActorTickEnabled(false);
}

bool ABSCreatureCharacter::TurnTo(float Yaw)
{
	const float Delta = static_cast<float>(FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, static_cast<double>(Yaw)));
	const BSLogic::EActionMotion Turn = BSLogic::ActionMotion::TurnFor(Delta);
	if (Turn == BSLogic::EActionMotion::None || bLow)
	{
		return false;
	}
	const EBSCreatureAnim Clip = Turn == BSLogic::EActionMotion::TurnLeft ? EBSCreatureAnim::TurnLeft
		: (Turn == BSLogic::EActionMotion::TurnRight ? EBSCreatureAnim::TurnRight : EBSCreatureAnim::Turn180);
	if (PlayAction(Clip) <= 0.f)
	{
		return false;
	}
	ActionMotion = Turn;
	ActionYaw = BSLogic::ActionMotion::TurnDegrees(Turn, Delta);
	return true;
}

void ABSCreatureCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!IsActing())
	{
		SetActorTickEnabled(false);
		return;
	}
	const float Before = BSLogic::ActionMotion::Share(ActionMotion, ActionTime);
	ActionTime += DeltaSeconds;
	const float Step = BSLogic::ActionMotion::Share(ActionMotion, ActionTime) - Before;
	if (Step > 0.f)
	{
		if (!FMath::IsNearlyZero(ActionYaw))
		{
			AddActorWorldRotation(FRotator(0.0, static_cast<double>(ActionYaw * Step), 0.0));
		}
		const float Forward = BSLogic::ActionMotion::ForwardCm(ActionMotion);
		if (Forward != 0.f)
		{
			AddActorWorldOffset(GetActorForwardVector() * static_cast<double>(Forward * Step), true);
		}
	}
	// The braking of the walk before it does not count.
	const bool bWalksOff = ActionTime > 0.5f && GetVelocity().SizeSquared2D() > FMath::Square(40.0);
	if (bWalksOff || ActionTime >= ActionSeconds)
	{
		StopAction();
	}
}

bool ABSCreatureCharacter::SetLow(bool bNewLow)
{
	bLow = bNewLow && HasClip(EBSCreatureAnim::Crouch) && HasClip(EBSCreatureAnim::Crawl) && HasClip(EBSCreatureAnim::StandUp);
	return bLow == bNewLow;
}

void ABSCreatureCharacter::SetGait(EBSCreatureGait InGait)
{
	Gait = InGait;
	float Speed = 105.f;
	switch (Gait)
	{
	case EBSCreatureGait::Slow: Speed = 62.f; break;
	case EBSCreatureGait::Walk: Speed = 105.f; break;
	case EBSCreatureGait::Fast: Speed = 210.f; break;
	// Slightly slower than a fresh sprint (405), much faster than an exhausted walk (172).
	case EBSCreatureGait::Run:  Speed = 385.f; break;
	}
	GetCharacterMovement()->MaxWalkSpeed = Speed;
}

void ABSCreatureCharacter::HandleMoved(float DeltaSeconds, FVector OldLocation, FVector OldVelocity)
{
	if (Presence != EBSCreaturePresence::Present || !GetCharacterMovement()->IsMovingOnGround())
	{
		return;
	}
	// Footsteps by distance: no notifies are needed in the imported clips.
	StrideDistance += static_cast<float>(FVector::Dist2D(OldLocation, GetActorLocation()));
	const float Stride = Gait == EBSCreatureGait::Run ? 165.f : (Gait == EBSCreatureGait::Fast ? 110.f : 82.f);
	if (StrideDistance < Stride)
	{
		return;
	}
	StrideDistance = 0.f;
	if (UBSAudioSubsystem* Audio = GetAudio(this))
	{
		const float Scale = Gait == EBSCreatureGait::Run ? 1.15f : (Gait == EBSCreatureGait::Slow ? 0.55f : 0.8f);
		Audio->PlayCueAt(TEXT("Wit_Step"), GetFeetLocation(), Scale);
	}
}

void ABSCreatureCharacter::HandleJointTimer()
{
	if (Presence == EBSCreaturePresence::Present && !bPosed)
	{
		const EBSCreatureState State = GetState();
		const bool bCalm = State != EBSCreatureState::Chase && State != EBSCreatureState::Attack;
		const bool bMoving = GetVelocity().SizeSquared2D() > 400.0;
		if (UBSAudioSubsystem* Audio = GetAudio(this))
		{
			if (bCalm && bMoving && FMath::FRand() < 0.35f)
			{
				Audio->PlayCueAttached(TEXT("Wit_WallDrag"), GetCapsuleComponent());
			}
			else if (bCalm && !bMoving && FMath::FRand() < 0.2f)
			{
				Audio->PlayCueAttached(TEXT("Wit_Whisper"), GetCapsuleComponent());
			}
			else
			{
				Audio->PlayCueAttached(TEXT("Wit_Joint"), GetCapsuleComponent());
			}
		}
	}
	GetWorldTimerManager().SetTimer(JointTimer, this, &ABSCreatureCharacter::HandleJointTimer, FMath::FRandRange(3.5f, 9.f), false);
}

void ABSCreatureCharacter::PlayVoice(FName Cue)
{
	if (UBSAudioSubsystem* Audio = GetAudio(this))
	{
		Audio->PlayCueAttached(Cue, GetCapsuleComponent());
	}
}

void ABSCreatureCharacter::StartLoops()
{
	if (UBSAudioSubsystem* Audio = GetAudio(this))
	{
		if (!BreathLoop)
		{
			BreathLoop = Audio->PlayCueAttached(TEXT("Wit_Breath"), GetCapsuleComponent());
		}
		if (!RumbleLoop)
		{
			RumbleLoop = Audio->PlayCueAttached(TEXT("Wit_LowRumble"), GetCapsuleComponent());
		}
	}
	GetWorldTimerManager().SetTimer(JointTimer, this, &ABSCreatureCharacter::HandleJointTimer, FMath::FRandRange(2.f, 5.f), false);
}

void ABSCreatureCharacter::StopLoops(float FadeSeconds)
{
	UBSAudioSubsystem* Audio = GetAudio(this);
	for (UAudioComponent* Loop : { BreathLoop.Get(), RumbleLoop.Get() })
	{
		if (Loop && Audio)
		{
			Audio->StopComponent(Loop, FadeSeconds);
		}
	}
	BreathLoop = nullptr;
	RumbleLoop = nullptr;
	if (GetWorld())
	{
		GetWorldTimerManager().ClearTimer(JointTimer);
	}
}

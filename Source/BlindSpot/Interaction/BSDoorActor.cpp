#include "Interaction/BSDoorActor.h"

#include "Camera/CameraComponent.h"
#include "CollisionQueryParams.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Interaction/BSWorldHelpers.h"
#include "Inventory/BSInventoryComponent.h"
#include "Materials/MaterialInterface.h"
#include "NavAreas/NavArea_Null.h"
#include "Player/BSPlayerCharacter.h"
#include "TimerManager.h"

namespace BSDoorTuning
{
	constexpr float OpenThreshold = 10.f;
	constexpr float GentleSpeed = 75.f;
	constexpr float CreatureSpeed = 150.f;
	constexpr float SlamSpeed = 480.f;
	constexpr float SlamImpact = 210.f;
	constexpr float TapSeconds = 0.25f;
	constexpr float TapDrag = 1.5f;
	constexpr float HandlePress = 38.f;
	constexpr float RattleSeconds = 0.9f;
	constexpr float PushFromDegrees = 8.f;
	constexpr float PeekRange = 115.f;
	constexpr float PeekLimitDegrees = 22.f;
}

ABSDoorActor::ABSDoorActor()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(SceneRoot);

	FrameComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Frame"));
	FrameComponent->SetupAttachment(SceneRoot);

	LeafPivot = CreateDefaultSubobject<USceneComponent>(TEXT("LeafPivot"));
	LeafPivot->SetupAttachment(SceneRoot);
	LeafPivot->SetMobility(EComponentMobility::Movable);

	LeafComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Leaf"));
	LeafComponent->SetupAttachment(LeafPivot);
	LeafComponent->SetMobility(EComponentMobility::Movable);
	LeafComponent->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
	// The navigation mesh runs through doorways; walkers open the leaf on arrival.
	LeafComponent->SetCanEverAffectNavigation(false);

	HandleComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Handle"));
	HandleComponent->SetupAttachment(LeafPivot);
	HandleComponent->SetMobility(EComponentMobility::Movable);
	HandleComponent->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	HandleComponent->SetCanEverAffectNavigation(false);

	KeyholeCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("KeyholeCamera"));
	KeyholeCamera->SetupAttachment(LeafPivot);
	KeyholeCamera->SetFieldOfView(38.f);
	KeyholeCamera->SetConstraintAspectRatio(false);
	KeyholeCamera->PostProcessSettings.bOverride_VignetteIntensity = true;
	KeyholeCamera->PostProcessSettings.VignetteIntensity = 2.2f;

	NavBlocker = CreateDefaultSubobject<UBoxComponent>(TEXT("NavBlocker"));
	NavBlocker->SetupAttachment(SceneRoot);
	NavBlocker->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	NavBlocker->SetCanEverAffectNavigation(false);
	// VERIFY-UE58: UShapeComponent::bDynamicObstacle is public and SetAreaClassOverride exists.
	NavBlocker->bDynamicObstacle = true;
	NavBlocker->SetAreaClassOverride(UNavArea_Null::StaticClass());
}

void ABSDoorActor::ConfigureModel()
{
	BSLogic::FDoorParams Params;
	Params.MaxTravel = FMath::Abs(MaxAngle);
	Model.Configure(Params);
}

void ABSDoorActor::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(FrameComponent, FrameMesh);
	BSWorld::ApplyMesh(LeafComponent, LeafMesh);
	BSWorld::ApplyMesh(HandleComponent, HandleMesh);
	HandleComponent->SetRelativeLocation(FVector(LeafWidth - HandleInset, 0.0, HandleHeight));
	NavBlocker->SetBoxExtent(FVector(LeafWidth * 0.5f, 20.f, LeafHeight * 0.5f));
	NavBlocker->SetRelativeLocation(FVector(LeafWidth * 0.5f, 0.0, LeafHeight * 0.5f));

	ConfigureModel();
	Model.Place(bStartOpen ? FMath::Abs(MaxAngle) : 0.f);
	ApplyAngle();
}

void ABSDoorActor::BeginPlay()
{
	Super::BeginPlay();
	// The model is not serialized with the level.
	ConfigureModel();
	Model.Place(bStartOpen ? FMath::Abs(MaxAngle) : 0.f);
	ApplyAngle();
	bReportedOpen = IsOpen();
	UpdateNavigation();
}

void ABSDoorActor::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	StopCreak(0.f);
	Super::EndPlay(EndPlayReason);
}

bool ABSDoorActor::IsOpen() const
{
	return Model.GetTravel() > BSDoorTuning::OpenThreshold;
}

void ABSDoorActor::Wake()
{
	SetActorTickEnabled(true);
}

void ABSDoorActor::ApplyAngle()
{
	LeafPivot->SetRelativeRotation(FRotator(0.0, SwingSign() * Model.GetTravel(), 0.0));
}

FTransform ABSDoorActor::LeafTransformAt(float Travel) const
{
	return FTransform(FRotator(0.0, SwingSign() * Travel, 0.0)) * SceneRoot->GetComponentTransform();
}

void ABSDoorActor::Open(bool bSlam)
{
	if (bLocked) { return; }
	bAIDriven = false;
	BlockedTime = 0.f;
	Model.DriveTo(Model.GetParams().MaxTravel * (bSlam ? 1.f : 0.88f), bSlam ? BSDoorTuning::SlamSpeed : BSDoorTuning::GentleSpeed);
	Wake();
}

void ABSDoorActor::Close(bool bSlam)
{
	bAIDriven = false;
	BlockedTime = 0.f;
	Model.DriveTo(0.f, bSlam ? BSDoorTuning::SlamSpeed : BSDoorTuning::GentleSpeed);
	Wake();
}

void ABSDoorActor::SetLocked(bool bNewLocked)
{
	if (bLocked == bNewLocked) { return; }
	bLocked = bNewLocked;
	UpdateNavigation();
}

void ABSDoorActor::UpdateNavigation()
{
	NavBlocker->SetCanEverAffectNavigation(bLocked);
}

void ABSDoorActor::RattleHandle()
{
	RattleTime = BSDoorTuning::RattleSeconds;
	BSWorld::PlayCueAttached(this, TEXT("Handle_Rattle"), HandleComponent);
	Wake();
}

bool ABSDoorActor::AIRequestOpen()
{
	const float Wanted = FMath::Min(70.f, Model.GetParams().MaxTravel * 0.8f);
	if (Model.GetTravel() >= Wanted) { return true; }
	if (bLocked) { return false; }
	if (bAIDriven && !Model.IsDriven() && BlockedTime > 0.f)
	{
		// The last attempt was wedged. Report it once, the next request tries again.
		BlockedTime = 0.f;
		bAIDriven = false;
		return false;
	}
	if (!bAIDriven || !Model.IsDriven())
	{
		bAIDriven = true;
		BlockedTime = 0.f;
		// The walker stands in the arc of a leaf that opens towards it.
		LeafComponent->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		GetWorldTimerManager().SetTimer(LeafCollisionTimer, this, &ABSDoorActor::RestoreLeafCollision, 2.5f, false);
		Model.DriveTo(Model.GetParams().MaxTravel * 0.92f, BSDoorTuning::CreatureSpeed);
		Wake();
	}
	return true;
}

void ABSDoorActor::RestoreLeafCollision()
{
	LeafComponent->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
}

void ABSDoorActor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (Model.IsAwake())
	{
		const float SpeedBefore = Model.GetSpeed();
		const BSLogic::FDoorStep Step = Model.Step(DeltaSeconds);
		if (Step.bMoved && !ClearPath(DeltaSeconds))
		{
			HandleBlocked(DeltaSeconds, SpeedBefore);
		}
		else
		{
			if (Step.bMoved) { BlockedTime = 0.f; }
			ApplyAngle();
			HandleStep(Step);
		}
	}
	UpdateCreak(FMath::Abs(Model.GetSpeed()));
	AnimateHandle(DeltaSeconds);

	const bool bHandleAtRest = RattleTime <= 0.f && FMath::IsNearlyZero(HandleAngle, 0.05f);
	if (!Model.IsAwake() && !bDragging && !bPeeking && bHandleAtRest)
	{
		StopCreak(0.2f);
		SetActorTickEnabled(false);
	}
}

bool ABSDoorActor::ClearPath(float DeltaSeconds)
{
	const FTransform Leaf = LeafTransformAt(Model.GetTravel());
	const FVector WorldScale = Leaf.GetScale3D().GetAbs();
	const FVector HalfSize(LeafWidth * 0.5f - 2.f, LeafThickness * 0.5f, LeafHeight * 0.5f - 5.f);
	const FVector Center = Leaf.TransformPosition(FVector(LeafWidth * 0.5f, 0.0, LeafHeight * 0.5f));

	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_PhysicsBody);
	Objects.AddObjectTypesToQuery(ECC_Pawn);
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(BSDoorSweep), false, this);
	TArray<FOverlapResult> Overlaps;
	GetWorld()->OverlapMultiByObjectType(Overlaps, Center, Leaf.GetRotation(), Objects, FCollisionShape::MakeBox(HalfSize * WorldScale), Query);
	if (Overlaps.IsEmpty())
	{
		WedgeTime = 0.f;
		return true;
	}

	const float TravelDirection = Model.GetTravel() >= Model.GetPreviousTravel() ? 1.f : -1.f;
	const FVector PushDirection = Leaf.GetUnitAxis(EAxis::Y) * (SwingSign() * TravelDirection);
	const double SpeedRadians = FMath::DegreesToRadians(FMath::Abs(Model.GetSpeed()));
	const APawn* PlayerPawn = BSWorld::GetPlayer(this);

	float PushedMass = 0.f;
	bool bStuck = false;
	for (const FOverlapResult& Overlap : Overlaps)
	{
		UPrimitiveComponent* Other = Overlap.GetComponent();
		const AActor* OtherActor = Overlap.GetActor();
		if (!Other || !OtherActor) { continue; }
		if (OtherActor->IsA<APawn>())
		{
			// Only the player's body stops a door; the creature is never pinned by one.
			if (OtherActor == PlayerPawn && Other == PlayerPawn->GetRootComponent() && !bAIDriven) { return false; }
			continue;
		}
		if (!Other->IsSimulatingPhysics()) { continue; }

		const FVector OtherCenter = Other->GetCenterOfMass();
		// Something already behind the movement is not in the way.
		if (FVector::DotProduct(OtherCenter - Center, PushDirection) < 0.0) { continue; }
		const float OtherMass = Other->GetMass();
		PushedMass += OtherMass;
		const double Arm = FMath::Max((OtherCenter - Leaf.GetLocation()).Size2D(), 10.0);
		const double LeafSpeed = FMath::Max(SpeedRadians * Arm, 20.0);
		const double AlongPush = FVector::DotProduct(Other->GetPhysicsLinearVelocity(), PushDirection);
		if (AlongPush < 4.0) { bStuck = true; }
		if (AlongPush < LeafSpeed) { Other->AddImpulse(PushDirection * (LeafSpeed - AlongPush) * 1.1, NAME_None, true); }
	}
	if (PushedMass <= 0.f)
	{
		WedgeTime = 0.f;
		return true;
	}
	if (PushedMass >= BlockMassKg) { return false; }

	// A light prop jammed against a wall stops the leaf as well, after a moment of pushing.
	WedgeTime = bStuck ? WedgeTime + DeltaSeconds : 0.f;
	if (WedgeTime > 0.2f) { return false; }
	Model.ScaleSpeed(1.f - 0.5f * PushedMass / FMath::Max(BlockMassKg, 1.f));
	return true;
}

void ABSDoorActor::HandleBlocked(float DeltaSeconds, float SpeedBefore)
{
	if (BlockedTime <= 0.f && FMath::Abs(SpeedBefore) > 90.f)
	{
		const FVector Location = LeafComponent->Bounds.Origin;
		const float Strength = FMath::Abs(SpeedBefore) / BSDoorTuning::SlamSpeed;
		BSWorld::PlayImpact(this, Surface, Location, Strength);
		BSWorld::MakeNoise(this, Location, Strength * 0.6f, EBSNoiseType::Door, LastUser.IsValid() ? static_cast<AActor*>(LastUser.Get()) : this);
	}
	Model.Reject(0.f);
	BlockedTime += DeltaSeconds;
	if (BlockedTime > 0.5f) { Model.CancelDrive(); }
}

void ABSDoorActor::HandleStep(const BSLogic::FDoorStep& Step)
{
	const FVector Location = LeafComponent->Bounds.Origin;
	AActor* Source = bAIDriven || !LastUser.IsValid() ? static_cast<AActor*>(this) : LastUser.Get();
	const double Now = GetWorld()->GetTimeSeconds();

	if (Step.bUnlatched) { HandleAngle = BSDoorTuning::HandlePress; }
	if (Step.bLatched)
	{
		const bool bSlammed = Step.ImpactSpeed > BSDoorTuning::SlamImpact;
		BSWorld::PlayCueAttached(this, bSlammed ? TEXT("Door_Slam") : TEXT("Door_Close"), LeafComponent);
		BSWorld::MakeNoise(this, Location, bSlammed ? 0.95f : 0.1f + Step.ImpactSpeed / 900.f, bSlammed ? EBSNoiseType::DoorSlam : EBSNoiseType::Door, Source);
		StopCreak(0.05f);
	}
	else if (Step.bHitStop && Step.ImpactSpeed > BSDoorTuning::SlamImpact)
	{
		const float Strength = Step.ImpactSpeed / BSDoorTuning::SlamSpeed;
		BSWorld::PlayImpact(this, Surface, Location, Strength);
		BSWorld::MakeNoise(this, Location, 0.75f * Strength, EBSNoiseType::DoorSlam, Source);
	}

	const float SpeedAbs = FMath::Abs(Model.GetSpeed());
	if (SpeedAbs > 55.f && Now >= NextNoiseTime)
	{
		NextNoiseTime = Now + 0.5;
		BSWorld::MakeNoise(this, Location, 0.12f + 0.45f * SpeedAbs / BSDoorTuning::SlamSpeed, EBSNoiseType::Door, Source);
	}
	ReportOpenState();
}

void ABSDoorActor::ReportOpenState()
{
	// Hysteresis: open above the threshold, closed only once the latch catches.
	const bool bNowOpen = bReportedOpen ? !Model.IsLatched() : IsOpen();
	if (bNowOpen == bReportedOpen) { return; }
	bReportedOpen = bNowOpen;
	OnDoorStateChanged.Broadcast(this, bNowOpen);
}

void ABSDoorActor::UpdateCreak(float SpeedAbs)
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (SpeedAbs < 4.f)
	{
		StopCreak(0.15f);
		return;
	}
	if (!Creak.IsValid() || !Creak->IsPlaying())
	{
		if (Now < NextCreakTime) { return; }
		NextCreakTime = Now + 0.8;
		const FName Cue = !CreakCue.IsNone() ? CreakCue : (LeafWidth > 130.f ? FName(TEXT("Gate_Creak")) : FName(TEXT("Door_Open")));
		Creak = BSWorld::PlayCueAttached(this, Cue, LeafComponent);
		if (!Creak.IsValid()) { return; }
		CreakBaseVolume = Creak->VolumeMultiplier;
	}
	// Eased open the hinge is nearly silent; pulled it groans, and rises in pitch.
	const float Intensity = FMath::Clamp(SpeedAbs / 170.f, 0.f, 1.f);
	Creak->SetVolumeMultiplier(CreakBaseVolume * FMath::Lerp(0.12f, 1.f, FMath::Sqrt(Intensity)));
	Creak->SetPitchMultiplier(FMath::Lerp(0.88f, 1.14f, Intensity));
}

void ABSDoorActor::StopCreak(float FadeSeconds)
{
	if (UAudioComponent* Sound = Creak.Get()) { Sound->FadeOut(FadeSeconds, 0.f); }
	Creak = nullptr;
}

void ABSDoorActor::AnimateHandle(float DeltaSeconds)
{
	float Goal = bDragging && Model.GetTravel() < 4.f ? BSDoorTuning::HandlePress : 0.f;
	if (RattleTime > 0.f)
	{
		RattleTime = FMath::Max(0.f, RattleTime - DeltaSeconds);
		const float Envelope = RattleTime / BSDoorTuning::RattleSeconds;
		Goal = BSDoorTuning::HandlePress * Envelope * FMath::Abs(FMath::Sin(RattleTime * 26.f));
	}
	HandleAngle = FMath::FInterpTo(HandleAngle, Goal, DeltaSeconds, RattleTime > 0.f ? 40.f : 14.f);
	HandleComponent->SetRelativeRotation(FRotator(-HandleAngle, 0.0, 0.0));
}

float ABSDoorActor::SideOf(const FVector& Location) const
{
	return LeafPivot->GetComponentTransform().InverseTransformPosition(Location).Y >= 0.0 ? 1.f : -1.f;
}

EBSInteractionType ABSDoorActor::GetInteractionType_Implementation() const
{
	// A drag freezes the camera, pointless on a door that cannot move.
	return bLocked && !bPeeking && !CanPeek(BSWorld::GetPlayer(this)) ? EBSInteractionType::Press : EBSInteractionType::Drag;
}

FName ABSDoorActor::ResolvePromptKey(const APawn* InstigatorPawn) const
{
	if (CanPeek(InstigatorPawn)) { return TEXT("Prompt_Keyhole"); }
	if (bLocked)
	{
		const UBSInventoryComponent* Inventory = InventoryOf(InstigatorPawn);
		return Inventory && !RequiredKey.IsNone() && Inventory->HasItem(RequiredKey) ? TEXT("Prompt_Unlock") : TEXT("Prompt_TryDoor");
	}
	return IsOpen() ? TEXT("Prompt_CloseDoor") : TEXT("Prompt_OpenDoor");
}

void ABSDoorActor::BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit)
{
	LastUser = InstigatorPawn;
	if (CanPeek(InstigatorPawn))
	{
		StartPeek(InstigatorPawn);
		return;
	}
	if (bLocked)
	{
		TryUnlock(InstigatorPawn);
		return;
	}
	bAIDriven = false;
	bDragging = true;
	bHandPushes = false;
	if (ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(InstigatorPawn)) { Player->PlayHands(EBSPlayerAnim::DoorGrip); }
	BlockedTime = 0.f;
	DragAmount = 0.f;
	DragStartTime = GetWorld()->GetTimeSeconds();
	Wake();
}

void ABSDoorActor::TryUnlock(APawn* User)
{
	const UBSInventoryComponent* Inventory = InventoryOf(User);
	ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(User);
	if (Inventory && !RequiredKey.IsNone() && Inventory->HasItem(RequiredKey))
	{
		const FBSItemRow* Key = UBSInventoryComponent::FindItem(RequiredKey);
		if (Player) { Player->PlayHands(EBSPlayerAnim::KeyUse, Key ? Key->Mesh.LoadSynchronous() : nullptr); }
		SetLocked(false);
		HandleAngle = BSDoorTuning::HandlePress * 0.5f;
		BSWorld::PlayCueAttached(this, TEXT("Door_Unlock"), HandleComponent);
		BSWorld::MakeNoise(this, HandleComponent->GetComponentLocation(), 0.12f, EBSNoiseType::Door, User);
		Wake();
		return;
	}
	if (Player) { Player->PlayHands(EBSPlayerAnim::DoorGrip); }
	RattleTime = BSDoorTuning::RattleSeconds * 0.5f;
	BSWorld::PlayCueAttached(this, TEXT("Door_Locked"), HandleComponent);
	BSWorld::MakeNoise(this, HandleComponent->GetComponentLocation(), 0.22f, EBSNoiseType::Door, User);
	BSWorld::Subtitle(this, RequiredKey.IsNone() ? TEXT("Msg_DoorBlocked") : TEXT("Msg_DoorLocked"));
	Wake();
}

void ABSDoorActor::DragInteract_Implementation(APawn* InstigatorPawn, FVector2D LookDelta, float DeltaTime)
{
	if (bPeeking)
	{
		PeekLook.X = FMath::Clamp(PeekLook.X + LookDelta.X * 0.5, -BSDoorTuning::PeekLimitDegrees, BSDoorTuning::PeekLimitDegrees);
		PeekLook.Y = FMath::Clamp(PeekLook.Y + LookDelta.Y * 0.5, -BSDoorTuning::PeekLimitDegrees * 0.6, BSDoorTuning::PeekLimitDegrees * 0.6);
		KeyholeCamera->SetRelativeRotation(PeekBase + FRotator(PeekLook.Y, PeekLook.X, 0.0));
		return;
	}
	if (!bDragging || !InstigatorPawn || LookDelta.IsNearlyZero()) { return; }

	// Mouse up pushes away from the player, mouse right pulls to the right, both projected on the leaf's arc.
	const FVector Tangent = LeafPivot->GetRightVector() * SwingSign();
	const FRotationMatrix View(FRotator(0.0, InstigatorPawn->GetViewRotation().Yaw, 0.0));
	const double Along = FVector::DotProduct(Tangent, View.GetUnitAxis(EAxis::X)) * LookDelta.Y
		+ FVector::DotProduct(Tangent, View.GetUnitAxis(EAxis::Y)) * LookDelta.X;
	DragAmount += static_cast<float>(FMath::Abs(Along));
	Model.Push(static_cast<float>(Along) * DragGain);
	Wake();
	// Unlatched and moving: from the handle to the leaf.
	if (!bHandPushes && Model.GetTravel() > BSDoorTuning::PushFromDegrees)
	{
		bHandPushes = true;
		if (ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(InstigatorPawn)) { Player->PlayHands(EBSPlayerAnim::DoorPush); }
	}
}

void ABSDoorActor::EndInteract_Implementation(APawn* InstigatorPawn)
{
	if (bPeeking)
	{
		StopPeek();
		return;
	}
	ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(InstigatorPawn);
	if (Player) { Player->ReleaseHands(); }
	if (!bDragging) { return; }
	bDragging = false;
	const bool bTap = GetWorld()->GetTimeSeconds() - DragStartTime < BSDoorTuning::TapSeconds && DragAmount < BSDoorTuning::TapDrag;
	if (!bTap) { return; }
	const bool bShove = Player && Player->IsRunning();
	if (IsOpen()) { Close(bShove); } else { Open(bShove); }
	if (Player)
	{
		Player->PlayHands(EBSPlayerAnim::DoorPush);
		Player->ReleaseHands();
	}
}

bool ABSDoorActor::GetHandTarget_Implementation(FTransform& OutTransform) const
{
	const float Side = LastUser.IsValid() ? SideOf(LastUser->GetActorLocation()) : 1.f;
	const FVector Grip(LeafWidth - HandleInset - 5.f, Side * (LeafThickness * 0.5f + 5.f), HandleHeight);
	const FRotator Palm(0.0, Side > 0.f ? -90.0 : 90.0, 0.0);
	OutTransform = FTransform(Palm, Grip) * LeafPivot->GetComponentTransform();
	OutTransform.SetScale3D(FVector::OneVector);
	return true;
}

bool ABSDoorActor::CanPeek(const APawn* User) const
{
	const ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(User);
	if (!bAllowKeyhole || !Player || !Model.IsLatched() || !Player->GetCamera()) { return false; }
	const UCharacterMovementComponent* Movement = Player->GetCharacterMovement();
	if (!Movement || !Movement->IsCrouching()) { return false; }
	const FVector Handle = LeafPivot->GetComponentTransform().TransformPosition(FVector(LeafWidth - HandleInset, 0.0, HandleHeight - 12.f));
	const FVector Offset = Handle - Player->GetCamera()->GetComponentLocation();
	return Offset.SizeSquared() < FMath::Square(BSDoorTuning::PeekRange)
		&& FVector::DotProduct(Offset.GetSafeNormal(), Player->GetCamera()->GetForwardVector()) > 0.7;
}

void ABSDoorActor::StartPeek(APawn* User)
{
	APlayerController* Controller = Cast<APlayerController>(User->GetController());
	if (!Controller) { return; }
	const float Side = SideOf(User->GetActorLocation());
	// Just past the far face, so neither leaf nor handle is in front of the near plane.
	KeyholeCamera->SetRelativeLocation(FVector(LeafWidth - HandleInset, -Side * (LeafThickness * 0.5f + 2.f), HandleHeight - 12.f));
	PeekBase = FRotator(0.0, Side > 0.f ? -90.0 : 90.0, 0.0);
	PeekLook = FVector2D::ZeroVector;
	KeyholeCamera->SetRelativeRotation(PeekBase);
	if (KeyholeCamera->PostProcessSettings.WeightedBlendables.Array.IsEmpty() && !KeyholeMaterial.IsNull())
	{
		if (UMaterialInterface* Mask = KeyholeMaterial.LoadSynchronous()) { KeyholeCamera->PostProcessSettings.AddBlendable(Mask, 1.f); }
	}
	bPeeking = true;
	Controller->SetViewTargetWithBlend(this, 0.35f, VTBlend_EaseInOut, 2.f);
	Wake();
}

void ABSDoorActor::StopPeek()
{
	bPeeking = false;
	APawn* User = LastUser.Get();
	APlayerController* Controller = User ? Cast<APlayerController>(User->GetController()) : nullptr;
	if (Controller && Controller->GetViewTarget() == this) { Controller->SetViewTargetWithBlend(User, 0.3f, VTBlend_EaseInOut, 2.f); }
}

float ABSDoorActor::GetSoundTransmission() const
{
	// Most of the gain comes from the first third of the arc.
	return FMath::Lerp(ClosedTransmission, 1.f, FMath::Clamp(FMath::Sqrt(Model.GetTravel() / 35.f), 0.f, 1.f));
}

float ABSDoorActor::GetSoundTransmissionBetween(const UObject* WorldContext, FVector From, FVector To)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	float Result = 1.f;
	if (!World) { return Result; }
	for (TActorIterator<ABSDoorActor> It(World); It; ++It)
	{
		const FTransform Doorway = It->GetActorTransform();
		const FVector A = Doorway.InverseTransformPosition(From);
		const FVector B = Doorway.InverseTransformPosition(To);
		if (A.Y * B.Y >= 0.0) { continue; }
		const FVector Crossing = FMath::Lerp(A, B, A.Y / (A.Y - B.Y));
		if (Crossing.X >= 0.0 && Crossing.X <= It->LeafWidth && Crossing.Z >= 0.0 && Crossing.Z <= It->LeafHeight)
		{
			Result *= It->GetSoundTransmission();
		}
	}
	return Result;
}

FName ABSDoorActor::GetSaveId_Implementation() const
{
	return PersistentId.IsNone() ? DoorId : PersistentId;
}

void ABSDoorActor::CaptureState_Implementation(FBSActorState& OutState) const
{
	BSState::SetFloat(OutState, TEXT("Angle"), Model.GetTravel());
	BSState::SetBool(OutState, TEXT("Locked"), bLocked);
}

void ABSDoorActor::RestoreState_Implementation(const FBSActorState& State)
{
	ConfigureModel();
	Model.Place(BSState::GetFloat(State, TEXT("Angle"), Model.GetTravel()));
	SetLocked(BSState::GetBool(State, TEXT("Locked"), bLocked));
	ApplyAngle();
	bReportedOpen = IsOpen();
}

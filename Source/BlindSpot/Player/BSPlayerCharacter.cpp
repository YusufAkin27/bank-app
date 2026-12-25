#include "Player/BSPlayerCharacter.h"

#include "AI/BSNoiseSystem.h"
#include "Audio/BSAudioSubsystem.h"
#include "BlindSpot.h"
#include "Camera/CameraComponent.h"
#include "CollisionQueryParams.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/BSGameplayTags.h"
#include "Core/BSProjectSettings.h"
#include "Core/Logic/WadingModel.h"
#include "Engine/GameInstance.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Horror/BSHorrorDirector.h"
#include "Horror/BSRealityComponent.h"
#include "InputAction.h"
#include "InputActionValue.h"
#include "Interaction/BSHidingSpot.h"
#include "Interaction/BSInteractionComponent.h"
#include "Inventory/BSInventoryComponent.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Player/BSFlashlightComponent.h"
#include "Player/BSInputConfig.h"
#include "Player/BSLightSensorComponent.h"
#include "Player/BSPlayerController.h"
#include "Player/BSStaminaComponent.h"
#include "Player/BSVitalsAudioComponent.h"
#include "UI/BSSettingsSubsystem.h"

namespace BSPlayerTuning
{
	constexpr float CapsuleRadius = 30.f;
	constexpr float CapsuleHalfHeight = 88.f;
	constexpr float CrouchedHalfHeight = 55.f;
	/** Presses shorter than this toggle; longer ones act as hold. */
	constexpr double TapSeconds = 0.3;
	constexpr float PitchLimit = 80.f;
	constexpr float SeatYawLimit = 115.f;
	constexpr float SeatPitchLimit = 45.f;
	constexpr float BodySetBack = 16.f;
	const FName UILock(TEXT("UI"));
	const FName DeathLock(TEXT("Dead"));
	const FName FlashlightItem(TEXT("Flashlight"));
	/** Time for the left hand to reach and close. */
	constexpr float GraspSeconds = 0.4f;
	constexpr float HandFadeSeconds = 0.18f;
	const FName BatteryItem(TEXT("Battery"));
	const FName HeldSocket(TEXT("prop_l"));

	/** Critically damped, frame-rate independent. */
	float SmoothDamp(float Current, float Target, float& Velocity, float SmoothTime, float DeltaSeconds)
	{
		const float Omega = 2.f / FMath::Max(0.0001f, SmoothTime);
		const float X = Omega * DeltaSeconds;
		const float Decay = 1.f / (1.f + X + 0.48f * X * X + 0.235f * X * X * X);
		const float Change = Current - Target;
		const float Temp = (Velocity + Omega * Change) * DeltaSeconds;
		Velocity = (Velocity - Omega * Temp) * Decay;
		return Target + (Change + Temp) * Decay;
	}

	FVector Bezier(const FVector& A, const FVector& B, const FVector& C, double T)
	{
		return FMath::Lerp(FMath::Lerp(A, B, T), FMath::Lerp(B, C, T), T);
	}
}

ABSPlayerCharacter::ABSPlayerCharacter(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	using namespace BSPlayerTuning;
	PrimaryActorTick.bCanEverTick = true;
	bUseControllerRotationYaw = true;
	bUseControllerRotationPitch = false;
	bUseControllerRotationRoll = false;

	GetCapsuleComponent()->InitCapsuleSize(CapsuleRadius, CapsuleHalfHeight);

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->MaxWalkSpeed = WalkSpeed;
	Movement->MaxWalkSpeedCrouched = CrouchSpeed;
	Movement->MaxAcceleration = 900.f;
	Movement->GroundFriction = 6.f;
	Movement->bUseSeparateBrakingFriction = true;
	Movement->BrakingFriction = 1.f;
	Movement->BrakingDecelerationWalking = 720.f;
	Movement->MaxStepHeight = 40.f;
	Movement->SetWalkableFloorAngle(46.f);
	Movement->SetCrouchedHalfHeight(CrouchedHalfHeight);
	Movement->GetNavAgentPropertiesRef().bCanCrouch = true;
	Movement->bCanWalkOffLedgesWhenCrouching = true;
	Movement->JumpZVelocity = 0.f;
	Movement->AirControl = 0.1f;
	Movement->Mass = 78.f;
	Movement->PushForceFactor = 120000.f;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(GetCapsuleComponent());
	Camera->SetRelativeLocation(FVector(0.f, 0.f, StandEyeHeight - CapsuleHalfHeight));
	Camera->bUsePawnControlRotation = false;   // placed in UpdateCamera
	Camera->SetFieldOfView(74.f);
	// VERIFY-UE58: first-person rendering fields as in the 5.6 first-person template.
	// First-person primitives are drawn shrunk towards the eye, which keeps the hands out of walls.
	Camera->bEnableFirstPersonScale = true;
	Camera->FirstPersonScale = 0.55f;

	// Everyone but the player sees this mesh: security cameras, mirrors, shadows.
	USkeletalMeshComponent* Body = GetMesh();
	Body->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -CapsuleHalfHeight), FRotator(0.f, -90.f, 0.f));
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetOwnerNoSee(true);
	Body->SetCastShadow(true);
	Body->SetCastHiddenShadow(true);
	Body->FirstPersonPrimitiveType = EFirstPersonPrimitiveType::WorldSpaceRepresentation;
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;

	HeadMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("HeadMesh"));
	HeadMesh->SetupAttachment(Body);
	HeadMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	HeadMesh->SetOwnerNoSee(true);
	HeadMesh->SetCastShadow(true);
	HeadMesh->SetCastHiddenShadow(true);
	HeadMesh->FirstPersonPrimitiveType = EFirstPersonPrimitiveType::WorldSpaceRepresentation;

	OwnerBody = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("OwnerBody"));
	OwnerBody->SetupAttachment(Body);
	OwnerBody->SetRelativeLocation(FVector(0.f, -BodySetBack, 0.f));   // mesh space: +Y is forward
	OwnerBody->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	OwnerBody->SetOnlyOwnerSee(true);
	OwnerBody->SetCastShadow(false);

	ArmsMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("ArmsMesh"));
	ArmsMesh->SetupAttachment(Camera);
	// Same skeleton and origin (between the feet) as the body.
	ArmsMesh->SetRelativeLocationAndRotation(FVector(-4.f, 0.f, -StandEyeHeight), FRotator(0.f, -90.f, 0.f));
	ArmsMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	ArmsMesh->SetOnlyOwnerSee(true);
	ArmsMesh->SetCastShadow(false);
	ArmsMesh->FirstPersonPrimitiveType = EFirstPersonPrimitiveType::FirstPerson;

	HeldMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HeldMesh"));
	HeldMesh->SetupAttachment(ArmsMesh, BSPlayerTuning::HeldSocket);
	HeldMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	HeldMesh->SetOnlyOwnerSee(true);
	HeldMesh->SetCastShadow(false);
	HeldMesh->FirstPersonPrimitiveType = EFirstPersonPrimitiveType::FirstPerson;
	HeldMesh->SetVisibility(false);

	Flashlight = CreateDefaultSubobject<UBSFlashlightComponent>(TEXT("Flashlight"));
	Flashlight->SetupAttachment(Camera);

	Interaction = CreateDefaultSubobject<UBSInteractionComponent>(TEXT("Interaction"));
	Inventory = CreateDefaultSubobject<UBSInventoryComponent>(TEXT("Inventory"));
	Stamina = CreateDefaultSubobject<UBSStaminaComponent>(TEXT("Stamina"));
	Reality = CreateDefaultSubobject<UBSRealityComponent>(TEXT("Reality"));
	Vitals = CreateDefaultSubobject<UBSVitalsAudioComponent>(TEXT("Vitals"));
	LightSensor = CreateDefaultSubobject<UBSLightSensorComponent>(TEXT("LightSensor"));
}

void ABSPlayerCharacter::BeginPlay()
{
	Super::BeginPlay();

	// Movement -> this actor (camera) -> flashlight -> skeletal poses, all in one frame.
	AddTickPrerequisiteComponent(GetCharacterMovement());
	for (USkeletalMeshComponent* Posed : { GetMesh(), OwnerBody.Get(), ArmsMesh.Get() })
	{
		Posed->AddTickPrerequisiteActor(this);          // the flashlight does not tick while it is not owned
		Posed->AddTickPrerequisiteComponent(Flashlight);
	}

	Inventory->OnInventoryChanged.AddDynamic(this, &ABSPlayerCharacter::HandleInventoryChanged);
	EyeHeight = StandEyeHeight;
	SpeedLimit = WalkSpeed;
	LoadMeshes();
	UpdateCamera(0.f);
}

void ABSPlayerCharacter::LoadMeshes()
{
	const UBSProjectSettings* Settings = UBSProjectSettings::Get();
	const auto Load = [](const TSoftObjectPtr<USkeletalMesh>& Asset) -> USkeletalMesh*
	{
		if (Asset.IsNull()) { return nullptr; }
		USkeletalMesh* Loaded = Asset.LoadSynchronous();
		if (!Loaded) { UE_LOG(LogBlindSpot, Warning, TEXT("Player mesh '%s' is missing."), *Asset.ToString()); }
		return Loaded;
	};
	const auto Setup = [](USkeletalMeshComponent* Component, USkeletalMesh* Asset, const TSoftClassPtr<UAnimInstance>& AnimClass)
	{
		Component->SetSkeletalMesh(Asset);
		UClass* Loaded = AnimClass.IsNull() ? nullptr : AnimClass.LoadSynchronous();
		Component->SetAnimInstanceClass(Loaded ? Loaded : UBSPlayerAnimInstance::StaticClass());
	};

	USkeletalMesh* ArmsAsset = Load(Settings->PlayerArmsMesh);
	if (ArmsAsset) { Setup(ArmsMesh, ArmsAsset, Settings->PlayerArmsAnimClass); }

	USkeletalMesh* BodyAsset = Load(Settings->PlayerBodyMesh);
	if (!BodyAsset) { return; }
	Setup(GetMesh(), BodyAsset, Settings->PlayerBodyAnimClass);
	Setup(OwnerBody, BodyAsset, Settings->PlayerBodyAnimClass);

	if (USkeletalMesh* HeadAsset = Load(Settings->PlayerHeadMesh))
	{
		HeadMesh->SetSkeletalMesh(HeadAsset);
		HeadMesh->SetLeaderPoseComponent(GetMesh());
	}

	// OwnerBody runs its own pose instead of following GetMesh(): followers cannot hide bones of their own.
	OwnerBody->HideBoneByName(TEXT("neck_01"), PBO_None);
	if (ArmsAsset)
	{
		OwnerBody->HideBoneByName(TEXT("upperarm_l"), PBO_None);
		OwnerBody->HideBoneByName(TEXT("upperarm_r"), PBO_None);
	}
	// A head that is part of the body mesh: hide its material sections as well, hair cards may hang below the neck bone.
	const int32 LODCount = BodyAsset->GetLODNum();
	const TArray<FSkeletalMaterial>& Materials = BodyAsset->GetMaterials();
	for (int32 Index = 0; Index < Materials.Num(); ++Index)
	{
		const FName Slot = Materials[Index].MaterialSlotName;
		if (Slot != TEXT("MI_Ply_Head") && Slot != TEXT("MI_Ply_Hair")) { continue; }
		// VERIFY-UE58: SectionIndex INDEX_NONE makes MaterialID the material slot.
		for (int32 LOD = 0; LOD < LODCount; ++LOD) { OwnerBody->ShowMaterialSection(Index, INDEX_NONE, false, LOD); }
	}
}

// ---------------------------------------------------------------------------------------------- input

const UBSInputConfig* ABSPlayerCharacter::GetInputConfig() const
{
	const ABSPlayerController* PlayerController = Cast<ABSPlayerController>(GetController());
	return PlayerController ? PlayerController->GetInputConfig() : nullptr;
}

void ABSPlayerCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);
	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	const UBSInputConfig* Config = GetInputConfig();
	if (!Input || !Config)
	{
		UE_LOG(LogBlindSpot, Error, TEXT("Player input needs EnhancedInputComponent and ABSPlayerController."));
		return;
	}
	Input->BindAction(Config->GetAction(BSInput::Move), ETriggerEvent::Triggered, this, &ABSPlayerCharacter::InputMove);
	Input->BindAction(Config->GetAction(BSInput::Move), ETriggerEvent::Completed, this, &ABSPlayerCharacter::InputMoveEnd);
	Input->BindAction(Config->GetAction(BSInput::Look), ETriggerEvent::Triggered, this, &ABSPlayerCharacter::InputLook);
	Input->BindAction(Config->GetAction(BSInput::LookStick), ETriggerEvent::Triggered, this, &ABSPlayerCharacter::InputLookStick);

	using FHandler = void (ABSPlayerCharacter::*)();
	const auto BindButton = [this, Input, Config](FName Action, FHandler Start, FHandler End)
	{
		Input->BindAction(Config->GetAction(Action), ETriggerEvent::Started, this, Start);
		if (End) { Input->BindAction(Config->GetAction(Action), ETriggerEvent::Completed, this, End); }
	};
	BindButton(BSInput::Run, &ABSPlayerCharacter::InputRunStart, &ABSPlayerCharacter::InputRunEnd);
	BindButton(BSInput::Crouch, &ABSPlayerCharacter::InputCrouchStart, &ABSPlayerCharacter::InputCrouchEnd);
	BindButton(BSInput::Interact, &ABSPlayerCharacter::InputInteractStart, &ABSPlayerCharacter::InputInteractEnd);
	BindButton(BSInput::Use, &ABSPlayerCharacter::InputUseStart, &ABSPlayerCharacter::InputUseEnd);
	BindButton(BSInput::Flashlight, &ABSPlayerCharacter::InputFlashlight, nullptr);
	BindButton(BSInput::Battery, &ABSPlayerCharacter::InputBattery, nullptr);
	BindButton(BSInput::LeanLeft, &ABSPlayerCharacter::InputLeanStart, &ABSPlayerCharacter::InputLeanEnd);
	BindButton(BSInput::Focus, &ABSPlayerCharacter::InputFocusStart, &ABSPlayerCharacter::InputFocusEnd);
}

void ABSPlayerCharacter::InputMove(const FInputActionValue& Value)
{
	if (!CanAct())
	{
		MoveInput = FVector2D::ZeroVector;
		return;
	}
	MoveInput = Value.Get<FVector2D>().GetClampedToMaxSize(1.0);
	if (!IsFree()) { return; }
	const FRotator Yaw(0.0, GetControlRotation().Yaw, 0.0);
	AddMovementInput(Yaw.RotateVector(FVector::ForwardVector), MoveInput.Y);
	AddMovementInput(Yaw.RotateVector(FVector::RightVector), MoveInput.X);
}

void ABSPlayerCharacter::InputMoveEnd(const FInputActionValue&)
{
	MoveInput = FVector2D::ZeroVector;
}

void ABSPlayerCharacter::InputLook(const FInputActionValue& Value)
{
	if (!CanAct()) { return; }
	const FBSUserSettings* Settings = GetSettings();
	const float Sensitivity = Settings ? Settings->MouseSensitivity : 1.f;
	ApplyLook(Value.Get<FVector2D>() * MouseDegrees * Sensitivity);
}

void ABSPlayerCharacter::InputLookStick(const FInputActionValue& Value)
{
	if (!CanAct()) { return; }
	const FBSUserSettings* Settings = GetSettings();
	const float Sensitivity = Settings ? Settings->GamepadSensitivity : 1.f;
	const FVector2D Stick = Value.Get<FVector2D>();
	// Squared response: fine aim near the centre, full speed at the rim.
	ApplyLook(Stick * Stick.Size() * StickDegreesPerSecond * Sensitivity * GetWorld()->GetDeltaSeconds());
}

void ABSPlayerCharacter::ApplyLook(const FVector2D& RawDegrees)
{
	const FBSUserSettings* Settings = GetSettings();
	FVector2D Degrees = RawDegrees * FMath::Lerp(1.f, FocusFovScale, FocusAlpha);
	if (Settings && Settings->bInvertY) { Degrees.Y = -Degrees.Y; }

	if (!GetController() || Interaction->HandleLookInput(Degrees)) { return; }
	LookThisFrame += Degrees;

	FRotator View = GetControlRotation().GetNormalized();
	View.Yaw += Degrees.X;
	View.Pitch += Degrees.Y;

	FRotator Center = FRotator::ZeroRotator;
	double YawLimit = 180.0;
	double PitchLimit = BSPlayerTuning::PitchLimit;
	if (HidePhase != EHidePhase::None && HidingSpot)
	{
		Center = HidingSpot->GetHideViewTransform().Rotator();
		YawLimit = HidingSpot->ViewYawLimit;
		PitchLimit = HidingSpot->ViewPitchLimit;
	}
	else if (bSeated && SeatComponent)
	{
		Center = SeatComponent->GetComponentRotation();
		YawLimit = BSPlayerTuning::SeatYawLimit;
		PitchLimit = BSPlayerTuning::SeatPitchLimit;
	}
	if (YawLimit < 180.0)
	{
		View.Yaw = Center.Yaw + FMath::Clamp(FRotator::NormalizeAxis(View.Yaw - Center.Yaw), -YawLimit, YawLimit);
	}
	View.Pitch = FMath::Clamp(View.Pitch, FMath::Max(Center.Pitch - PitchLimit, -80.0), FMath::Min(Center.Pitch + PitchLimit, 80.0));
	View.Roll = 0.0;
	GetController()->SetControlRotation(View);
}

void ABSPlayerCharacter::InputRunStart()
{
	if (!CanAct()) { return; }
	bRunHeld = true;
	RunPressTime = GetWorld()->GetTimeSeconds();
	if (bRunLatched)
	{
		bRunLatched = false;
		bRunHeld = false;
		return;
	}
	if (bCrouchWanted)
	{
		bCrouchWanted = false;
		UnCrouch();
	}
}

void ABSPlayerCharacter::InputRunEnd()
{
	// Holding a stick click while steering is uncomfortable: on a gamepad a tap runs until the stick is released.
	const APlayerController* PlayerController = GetController<APlayerController>();
	const UBSInputConfig* Config = GetInputConfig();
	const bool bKeyboard = PlayerController && Config && PlayerController->WasInputKeyJustReleased(Config->GetKey(BSInput::Run, false));
	if (bRunHeld && !bKeyboard && GetWorld()->GetTimeSeconds() - RunPressTime < BSPlayerTuning::TapSeconds) { bRunLatched = true; }
	bRunHeld = false;
}

void ABSPlayerCharacter::InputCrouchStart()
{
	bStoodUpOnPress = false;
	if (!CanAct() || !IsFree()) { return; }
	if (bCrouchWanted)
	{
		bCrouchWanted = false;
		bStoodUpOnPress = true;
		UnCrouch();
		return;
	}
	if (WaterDepth > 40.f) { return; }
	bCrouchWanted = true;
	CrouchPressTime = GetWorld()->GetTimeSeconds();
	Crouch();
}

void ABSPlayerCharacter::InputCrouchEnd()
{
	if (bCrouchWanted && !bStoodUpOnPress && GetWorld()->GetTimeSeconds() - CrouchPressTime > BSPlayerTuning::TapSeconds)
	{
		bCrouchWanted = false;
		UnCrouch();
	}
}

void ABSPlayerCharacter::InputInteractStart()
{
	if (!CanAct()) { return; }
	HandReachUntil = GetWorld()->GetTimeSeconds() + 0.6;
	Interaction->StartInteract();
}

void ABSPlayerCharacter::InputInteractEnd()
{
	Interaction->StopInteract();
}

void ABSPlayerCharacter::InputUseStart()
{
	if (!CanAct()) { return; }
	if (Interaction->IsCarrying())
	{
		bThrowCharging = true;
		UsePressTime = GetWorld()->GetTimeSeconds();
		return;
	}
	InputInteractStart();
}

void ABSPlayerCharacter::InputUseEnd()
{
	if (bThrowCharging)
	{
		bThrowCharging = false;
		constexpr double FullChargeSeconds = 0.9;
		Interaction->ThrowCarried(static_cast<float>(FMath::Clamp((GetWorld()->GetTimeSeconds() - UsePressTime) / FullChargeSeconds, 0.0, 1.0)));
		return;
	}
	Interaction->StopInteract();
}

void ABSPlayerCharacter::InputFlashlight()
{
	if (!CanAct()) { return; }
	const bool bWasOn = Flashlight->IsOn();
	Flashlight->Toggle();
	if (Flashlight->IsOn() != bWasOn) { PlayHands(EBSPlayerAnim::FlashlightToggle); }
}

void ABSPlayerCharacter::InputBattery()
{
	if (!CanAct() || !Flashlight->ReloadBattery(GetHandClipSeconds(EBSPlayerAnim::BatteryChange))) { return; }
	const FBSItemRow* Row = UBSInventoryComponent::FindItem(BSPlayerTuning::BatteryItem);
	PlayHands(EBSPlayerAnim::BatteryChange, Row ? Row->Mesh.LoadSynchronous() : nullptr);
}

void ABSPlayerCharacter::ReleaseHeldInput()
{
	MoveInput = FVector2D::ZeroVector;
	bRunHeld = false;
	bRunLatched = false;
	bLeanHeld = false;
	bFocusHeld = false;
	bThrowCharging = false;
	// Releasing the use key would throw a carried prop; keep holding it behind menus.
	if (!Interaction->IsCarrying()) { Interaction->StopInteract(); }
}

void ABSPlayerCharacter::SetInputLocked(bool bLocked, FName Reason)
{
	const bool bWasLocked = IsInputLocked();
	if (bLocked) { InputLocks.Add(Reason); }
	else { InputLocks.Remove(Reason); }

	if (!bWasLocked && IsInputLocked()) { ReleaseHeldInput(); }
	// The interaction component already ignores open menus; anything else (cinematic, travel, death) lets go of props too.
	const int32 OtherLocks = InputLocks.Num() - (InputLocks.Contains(BSPlayerTuning::UILock) ? 1 : 0);
	Interaction->SetInteractionEnabled(OtherLocks == 0);
}

// ---------------------------------------------------------------------------------------------- frame

const FBSUserSettings* ABSPlayerCharacter::GetSettings() const
{
	const UGameInstance* GameInstance = GetGameInstance();
	const UBSSettingsSubsystem* Settings = GameInstance ? GameInstance->GetSubsystem<UBSSettingsSubsystem>() : nullptr;
	return Settings ? &Settings->Get() : nullptr;
}

float ABSPlayerCharacter::GetUserHeadBob() const
{
	const FBSUserSettings* Settings = GetSettings();
	return Settings ? Settings->HeadBob : 1.f;
}

float ABSPlayerCharacter::GetUserCameraShake() const
{
	const FBSUserSettings* Settings = GetSettings();
	return Settings ? Settings->CameraShake : 1.f;
}

FVector ABSPlayerCharacter::GetFeetLocation() const
{
	return GetActorLocation() - FVector(0.0, 0.0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
}

FVector ABSPlayerCharacter::GetPawnViewLocation() const
{
	return Camera ? Camera->GetComponentLocation() : Super::GetPawnViewLocation();
}

void ABSPlayerCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Health.Tick(DeltaSeconds);
	UpdateMovement(DeltaSeconds);
	if (HidePhase != EHidePhase::None) { UpdateHiding(DeltaSeconds); }
	if (bSeated) { UpdateSeat(); }
	UpdateCamera(DeltaSeconds);
	UpdateHands(DeltaSeconds);
	UpdateFeedback(DeltaSeconds);
	UpdateBehaviour(DeltaSeconds);
	LookThisFrame = FVector2D::ZeroVector;
}

void ABSPlayerCharacter::UpdateMovement(float DeltaSeconds)
{
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	const bool bGrounded = IsFree() && Movement->IsMovingOnGround();
	const float Speed = bGrounded ? static_cast<float>(GetVelocity().Size2D()) : 0.f;

	if (MoveInput.SizeSquared() < 0.01) { bRunLatched = false; }
	const bool bWantsRun = CanAct() && IsFree() && (bRunHeld || bRunLatched) && MoveInput.Y > 0.25 && !bCrouched && !bFocusHeld
		&& Stamina->CanRun() && BSLogic::WadingModel::CanRun(WaterDepth) && !Interaction->IsDragging();
	bRunning = bWantsRun && Speed > WalkSpeed * 0.8f;

	float Target = bCrouched ? CrouchSpeed : (bWantsRun ? RunSpeed * Stamina->GetRunSpeedScale() : WalkSpeed);
	if (MoveInput.Y < -0.1) { Target *= 0.74f; }
	else if (MoveInput.Y < 0.1) { Target *= 0.88f; }
	Target *= BSLogic::WadingModel::SpeedScale(WaterDepth) * (1.f - 0.2f * Health.GetInjury01()) * (1.f - 0.55f * LeanAlpha);
	if (Interaction->IsCarrying()) { Target *= 0.85f; }
	if (bFocusHeld) { Target *= 0.75f; }
	SpeedLimit = FMath::FInterpConstantTo(SpeedLimit, Target, DeltaSeconds, Target > SpeedLimit ? 430.f : 640.f);
	Movement->MaxWalkSpeed = SpeedLimit;
	Movement->MaxWalkSpeedCrouched = SpeedLimit;

	Stamina->Advance(DeltaSeconds, bRunning, Speed > 12.f, bCrouched);
	RunAlpha = FMath::FInterpTo(RunAlpha, FMath::Clamp((Speed - WalkSpeed * 1.1f) / (RunSpeed * 0.8f - WalkSpeed), 0.f, 1.f), DeltaSeconds, 6.f);

	BSLogic::HeadBobInput Input;
	Input.Speed = Speed;
	Input.RunAlpha = RunAlpha;
	Input.CrouchAlpha = CrouchAlpha;
	Input.Fatigue = Stamina->GetBreathIntensity();
	Input.bGrounded = bGrounded;
	GaitOutput = Gait.Tick(DeltaSeconds, Input, GetUserHeadBob(), GetUserCameraShake());
	if (GaitOutput.bFootPlant) { HandleFootPlant(GaitOutput.bLeftFoot, 1.f); }
}

void ABSPlayerCharacter::HandleFootPlant(bool bLeftFoot, float Strength)
{
	const FVector Foot = GetFeetLocation() + GetActorRightVector() * (bLeftFoot ? -11.0 : 11.0);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(BSFootstep), true, this);
	Params.bReturnPhysicalMaterial = true;
	FHitResult Hit;
	EBSSurface Surface = EBSSurface::Default;
	if (GetWorld()->LineTraceSingleByChannel(Hit, Foot + FVector(0.0, 0.0, 40.0), Foot - FVector(0.0, 0.0, 30.0), ECC_Visibility, Params))
	{
		Surface = UBSAudioSubsystem::SurfaceFromPhysMat(Hit.PhysMaterial.Get());
	}
	if (WaterDepth > 0.f) { Surface = EBSSurface::Water; }

	const UGameInstance* GameInstance = GetGameInstance();
	if (UBSAudioSubsystem* Audio = GameInstance ? GameInstance->GetSubsystem<UBSAudioSubsystem>() : nullptr)
	{
		Audio->PlayFootstep(Surface, Foot, bRunning, bCrouched);
	}

	float SurfaceScale = 1.f;
	switch (Surface)
	{
	case EBSSurface::Glass:  SurfaceScale = 1.7f; break;
	case EBSSurface::Metal:  SurfaceScale = 1.35f; break;
	case EBSSurface::Water:  SurfaceScale = BSLogic::WadingModel::NoiseScale(FMath::Max(WaterDepth, 1.f)); break;
	case EBSSurface::Wood:   SurfaceScale = 1.15f; break;
	case EBSSurface::Fabric: SurfaceScale = 0.45f; break;
	case EBSSurface::Mud:
	case EBSSurface::Dirt:   SurfaceScale = 0.7f; break;
	default: break;
	}
	const float Base = bCrouched ? 0.1f : FMath::Lerp(0.34f, 0.8f, RunAlpha);
	UBSNoiseSystem::MakeNoise(this, Foot, FMath::Clamp(Base * SurfaceScale * Strength, 0.f, 1.f),
		bRunning ? EBSNoiseType::Run : EBSNoiseType::Footstep, this);
}

void ABSPlayerCharacter::UpdateCamera(float DeltaSeconds)
{
	using namespace BSPlayerTuning;
	const float TargetEye = Health.IsDead() ? 24.f : (bCrouched ? CrouchEyeHeight : StandEyeHeight);
	EyeHeight = DeltaSeconds > 0.f ? SmoothDamp(EyeHeight, TargetEye, EyeVelocity, Health.IsDead() ? 0.32f : 0.16f, DeltaSeconds) : TargetEye;
	CrouchAlpha = FMath::Clamp((StandEyeHeight - EyeHeight) / (StandEyeHeight - CrouchEyeHeight), 0.f, 1.f);
	DeathAlpha = FMath::FInterpConstantTo(DeathAlpha, Health.IsDead() ? 1.f : 0.f, DeltaSeconds, 0.9f);

	const bool bCanLean = bLeanHeld && CanAct() && IsFree() && !bRunning;
	LeanAlpha = FMath::FInterpTo(LeanAlpha, bCanLean ? 1.f : 0.f, DeltaSeconds, 7.f);
	BagAlpha = FMath::FInterpTo(BagAlpha, bBagGesture ? 1.f : 0.f, DeltaSeconds, 8.f);
	FocusAlpha = FMath::FInterpTo(FocusAlpha, bFocusHeld && CanAct() ? 1.f : 0.f, DeltaSeconds, 9.f);
	LandingDip = FMath::FInterpTo(LandingDip, 0.f, DeltaSeconds, 7.f);
	HitKick = FMath::VInterpTo(HitKick, FVector::ZeroVector, DeltaSeconds, 5.f);

	const FRotator Control = GetControlRotation().GetNormalized();
	const FQuat YawOnly = FRotator(0.0, Control.Yaw, 0.0).Quaternion();
	const FVector Forward = YawOnly.GetForwardVector();
	const FVector Right = YawOnly.GetRightVector();
	const FVector Up = FVector::UpVector;

	FVector Anchor;
	FVector Offset = Right * GaitOutput.Lateral + Forward * GaitOutput.Forward + Up * (GaitOutput.Vertical - LandingDip);
	float SeatRoll = 0.f;
	if (HidePhase != EHidePhase::None)
	{
		Anchor = HideEye;
		StepOffset = 0.f;
	}
	else if (bSeated && SeatComponent)
	{
		Anchor = SeatComponent->GetComponentLocation();
		// The head swings out a little when he looks over his shoulder.
		const double Turn = FRotator::NormalizeAxis(Control.Yaw - SeatComponent->GetComponentRotation().Yaw);
		Offset += SeatComponent->GetRightVector() * (FMath::Sin(FMath::DegreesToRadians(Turn)) * 7.0);
		SeatRoll = static_cast<float>(SeatComponent->GetComponentRotation().Roll) * 0.7f;
		StepOffset = 0.f;
	}
	else
	{
		const FVector Feet = GetFeetLocation();
		const bool bGrounded = GetCharacterMovement()->IsMovingOnGround();
		StepOffset = Steps.Tick(DeltaSeconds, static_cast<float>(Feet.Z), bGrounded);
		Anchor = Feet + Up * (EyeHeight + StepOffset);

		// Looking down moves the eyes in front of the chest, so the body is seen and not the inside of the neck.
		const float LookDown = FMath::SmoothStep(20.f, 75.f, static_cast<float>(-Control.Pitch));
		Offset += Forward * (13.f * LookDown) - Up * (4.f * LookDown);
		Offset += Right * (-LeanDistance * LeanAlpha) - Up * (7.f * LeanAlpha);
	}

	FVector Location = Anchor + Offset;
	if (IsFree() && DeltaSeconds > 0.f)
	{
		// The capsule axis is always free space; whatever leaves it is swept back against walls, ceilings and door leaves.
		const FCollisionQueryParams Params(SCENE_QUERY_STAT(BSCamera), false, this);
		FHitResult Hit;
		if (GetWorld()->SweepSingleByChannel(Hit, Anchor, Location, FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(CameraRadius), Params))
		{
			Location = Hit.bStartPenetrating ? Anchor : FVector(Hit.Location);
			// Lean only as far as the wall allows, so the roll matches the offset.
			if (LeanAlpha > 0.01f)
			{
				const double Reached = FVector::DotProduct(Location - Anchor, -Right) / LeanDistance;
				LeanAlpha = FMath::Min(LeanAlpha, static_cast<float>(FMath::Clamp(Reached + 0.05, 0.0, 1.0)));
			}
		}
	}

	const float Shake = GetUserCameraShake();
	FRotator Rotation = Control;
	Rotation.Pitch += GaitOutput.Pitch - 15.f * BagAlpha + HitKick.X * Shake - LandingDip * 0.25f;
	Rotation.Yaw += GaitOutput.Yaw - 9.f * BagAlpha + HitKick.Y * Shake;
	Rotation.Roll = GaitOutput.Roll - LeanRoll * LeanAlpha + HitKick.Z * Shake + SeatRoll + DeathRollSign * 62.f * FMath::SmoothStep(0.f, 1.f, DeathAlpha);
	Rotation.Pitch = FMath::Clamp(Rotation.Pitch, -88.0, 88.0);
	Camera->SetWorldLocationAndRotation(Location, Rotation);

	const FBSUserSettings* Settings = GetSettings();
	const float BaseFov = Settings ? Settings->Fov : 74.f;
	const float Fov = BaseFov * FMath::Lerp(1.f, FocusFovScale, FocusAlpha) + 4.f * RunAlpha * Shake;
	Camera->SetFieldOfView(DeltaSeconds > 0.f ? FMath::FInterpTo(Camera->FieldOfView, Fov, DeltaSeconds, 12.f) : Fov);
}

void ABSPlayerCharacter::UpdateHands(float DeltaSeconds)
{
	const FVector Eye = Camera->GetComponentLocation();
	const FVector Forward = Camera->GetForwardVector();

	constexpr float WallReach = 78.f;
	float Near = 0.f;
	FHitResult Hit;
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(BSHands), false, this);
	if (IsFree() && GetWorld()->SweepSingleByChannel(Hit, Eye, Eye + Forward * WallReach, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(7.f), Params))
	{
		Near = 1.f - Hit.Distance / WallReach;
	}
	WallProximity = FMath::FInterpTo(WallProximity, Near, DeltaSeconds, 9.f);

	// Hands trail the view a little and settle.
	const FVector2D Rate = DeltaSeconds > 0.f ? LookThisFrame / DeltaSeconds : FVector2D::ZeroVector;
	LookRate = FMath::Vector2DInterpTo(LookRate, Rate, DeltaSeconds, 10.f);
	const FVector SwayTarget(0.0, FMath::Clamp(-LookRate.X * 0.012, -3.0, 3.0), FMath::Clamp(-LookRate.Y * 0.012, -2.5, 2.5));
	HandSway = FMath::VInterpTo(HandSway, SwayTarget, DeltaSeconds, 8.f);

	const FVector Motion = HandSway + FVector(-13.f * WallProximity, GaitOutput.Lateral * 0.5f, -5.f * WallProximity + GaitOutput.Vertical * 0.45f - 5.f * RunAlpha);
	Flashlight->SetHandMotion(Motion, FRotator(-7.f * WallProximity - 6.f * RunAlpha + GaitOutput.Vertical * 0.35f, GaitOutput.Lateral * 0.7f, 0.f));
	ArmsMesh->SetRelativeLocation(FVector(-4.f - 9.f * WallProximity, 0.f, -StandEyeHeight) + HandSway * 0.5);

	UpdateHandAction(DeltaSeconds);
	const bool bReaching = Interaction->IsDragging() || HandAction == EBSPlayerAnim::KeyUse || GetWorld()->GetTimeSeconds() < HandReachUntil;
	FTransform Target;
	const bool bHasTarget = bReaching && IsFree() && !Interaction->IsCarrying() && Interaction->GetHandTarget(Target)
		&& FVector::DistSquared(Target.GetLocation(), Eye) < FMath::Square(100.0);
	if (bHasTarget) { Hands.LeftTarget = Target; }
	Hands.LeftAlpha = FMath::FInterpTo(Hands.LeftAlpha, bHasTarget ? 1.f : 0.f, DeltaSeconds, bHasTarget ? 11.f : 7.f);
	const bool bHoldsLight = Flashlight->IsOwned() && IsFree() && !Health.IsDead();
	Hands.RightAlpha = FMath::FInterpTo(Hands.RightAlpha, bHoldsLight ? 1.f : 0.f, DeltaSeconds, 10.f);
}

float ABSPlayerCharacter::GetHandClipSeconds(EBSPlayerAnim Anim) const
{
	const UBSPlayerAnimInstance* Arms = Cast<UBSPlayerAnimInstance>(ArmsMesh->GetAnimInstance());
	return Arms ? Arms->GetClipSeconds(Anim) : 0.f;
}

float ABSPlayerCharacter::PlayHands(EBSPlayerAnim Anim, UStaticMesh* Held, const AActor* TakenFrom)
{
	const float Seconds = GetHandClipSeconds(Anim);
	if (Seconds <= 0.f || Health.IsDead()) { return 0.f; }

	StopHands();
	HandAction = Anim;
	++HandSerial;
	HandTime = 0.f;
	HandSeconds = Seconds;
	bHandsHeld = Anim == EBSPlayerAnim::DoorGrip || Anim == EBSPlayerAnim::DoorPush || Anim == EBSPlayerAnim::DrawerOpen;
	// A sheet comes to the eyes: the hand must not stay at the place where it lay.
	const bool bLifts = Anim == EBSPlayerAnim::PhotoInspect || Anim == EBSPlayerAnim::DocumentRead;
	if (bLifts) { HandReachUntil = GetWorld()->GetTimeSeconds() + BSPlayerTuning::GraspSeconds; }
	// VERIFY-UE58: DoesSocketExist is also true for a bone name.
	if (Held && ArmsMesh->DoesSocketExist(BSPlayerTuning::HeldSocket))
	{
		HandClosesAt = TakenFrom ? FMath::Min(BSPlayerTuning::GraspSeconds, Seconds * 0.4f) : 0.f;
		HeldFrom = TakenFrom ? TakenFrom->GetActorTransform() : FTransform::Identity;
		HeldMesh->SetStaticMesh(Held);
		HeldMesh->SetVisibility(true);
	}
	UpdateHandAction(0.f);
	return Seconds;
}

void ABSPlayerCharacter::StopHands()
{
	HandAction = EBSPlayerAnim::None;
	bHandsHeld = false;
	HeldMesh->SetVisibility(false);
}

void ABSPlayerCharacter::UpdateHandAction(float DeltaSeconds)
{
	if (HandAction == EBSPlayerAnim::None) { return; }
	const float Before = HandTime;
	HandTime += DeltaSeconds;
	if (HandTime < HandClosesAt && HeldMesh->IsVisible())
	{
		HeldMesh->SetWorldTransform(HeldFrom);
	}
	else if (Before <= HandClosesAt)
	{
		HeldMesh->SetRelativeTransform(FTransform::Identity);
	}
	// The pose fades out over the last frames of the clip.
	if (!bHandsHeld && HandTime >= HandSeconds - BSPlayerTuning::HandFadeSeconds) { StopHands(); }
}

FBSPlayerAnimState ABSPlayerCharacter::MakeAnimState() const
{
	FBSPlayerAnimState Out;
	Out.Hands = Hands;
	Out.Hands.RightTarget = Flashlight->GetGripTransform();
	Out.MoveDirection = GetVelocity().GetSafeNormal2D();
	Out.LeftFootCycle = Gait.GetLeftFootCycle();
	Out.StrideWeight = Gait.GetWeight();
	BSLogic::HeadBobInput Input;
	Input.RunAlpha = RunAlpha;
	Input.CrouchAlpha = CrouchAlpha;
	Out.StepLength = BSLogic::HeadBobModel::GetStepLength(Input);
	Out.RunAlpha = RunAlpha;
	Out.CrouchAlpha = CrouchAlpha;
	Out.LeanAlpha = LeanAlpha;
	Out.BagAlpha = BagAlpha;
	Out.ViewPitch = static_cast<float>(GetControlRotation().GetNormalized().Pitch);
	Out.Action = HandAction;
	Out.ActionSerial = HandSerial;
	Out.bSeated = bSeated;
	Out.bDead = Health.IsDead();
	return Out;
}

void ABSPlayerCharacter::UpdateFeedback(float DeltaSeconds)
{
	const UBSHorrorDirector* Director = GetWorld()->GetSubsystem<UBSHorrorDirector>();
	const float Tension = Director ? Director->GetTension() * 0.01f : 0.f;
	const float DarkFear = FMath::Clamp(GetDarknessSeconds() / 60.f, 0.f, 1.f) * 0.3f;
	const float TargetFear = FMath::Clamp(FMath::Max(Tension, Health.GetInjury01() * 0.8f) + DarkFear, 0.f, 1.f);
	Fear = FMath::FInterpTo(Fear, TargetFear, DeltaSeconds, TargetFear > Fear ? 1.6f : 0.35f);
	Vitals->SetSilenced(Health.IsDead());
	Vitals->SetState(Stamina->GetBreathIntensity(), Fear, Health.GetInjury01(), IsHidden_BS());

	const FBSUserSettings* Settings = GetSettings();
	const float Pulse = Health.GetHitPulse() * (Settings && Settings->bReduceFlashes ? 0.35f : 1.f);
	const float Amount = FMath::Clamp(FMath::Max(Health.GetInjury01() * 0.85f, Pulse), 0.f, 1.f);
	Camera->PostProcessBlendWeight = Amount;
	if (Amount > 0.f)
	{
		FPostProcessSettings& Post = Camera->PostProcessSettings;
		Post.bOverride_VignetteIntensity = true;
		Post.VignetteIntensity = 1.15f;
		Post.bOverride_ColorSaturation = true;
		Post.ColorSaturation = FVector4(0.75, 0.35, 0.35, 1.0);
		Post.bOverride_ColorGain = true;
		Post.ColorGain = FVector4(1.0, 0.82, 0.8, 1.0);
		const bool bFringe = !Settings || Settings->ChromaticAberration > 0.f;
		Post.bOverride_SceneFringeIntensity = bFringe;
		Post.SceneFringeIntensity = 2.5f * (Settings ? Settings->ChromaticAberration : 1.f);
	}
}

void ABSPlayerCharacter::UpdateBehaviour(float DeltaSeconds)
{
	if (!IsFree() || !CanAct()) { LookBack.ResetHeading(); }
	LookBack.Tick(DeltaSeconds, static_cast<float>(GetControlRotation().Yaw));

	if (IsFree() && GetVelocity().SizeSquared2D() > 144.0)
	{
		RunFraction = FMath::FInterpTo(RunFraction, bRunning ? 1.f : 0.f, DeltaSeconds, 1.f / 40.f);
	}
	LightSensor->SetOwnLight(Flashlight->GetOutput01());
}

// ---------------------------------------------------------------------------------------------- state

void ABSPlayerCharacter::OnStartCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust)
{
	Super::OnStartCrouch(HalfHeightAdjust, ScaledHalfHeightAdjust);
	bCrouched = true;
}

void ABSPlayerCharacter::OnEndCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust)
{
	Super::OnEndCrouch(HalfHeightAdjust, ScaledHalfHeightAdjust);
	bCrouched = false;
}

void ABSPlayerCharacter::Landed(const FHitResult& Hit)
{
	const float FallSpeed = static_cast<float>(-GetVelocity().Z);
	Super::Landed(Hit);
	if (FallSpeed < 150.f) { return; }
	LandingDip = FMath::Clamp(FallSpeed * 0.022f, 0.f, 15.f) * GetUserHeadBob();
	HandleFootPlant(true, FMath::Clamp(FallSpeed / 300.f, 1.f, 2.5f));
}

void ABSPlayerCharacter::TeleportSucceeded(bool bIsATest)
{
	Super::TeleportSucceeded(bIsATest);
	if (bIsATest) { return; }
	Steps.Reset();
	LookBack.ResetHeading();
	if (Flashlight) { Flashlight->SnapToCamera(); }
}

bool ABSPlayerCharacter::IsCrouchedQuiet() const
{
	return bCrouched && GetVelocity().SizeSquared2D() < FMath::Square(CrouchSpeed * 1.15);
}

void ABSPlayerCharacter::SetWaterDepth(float DepthCm)
{
	WaterDepth = FMath::Clamp(DepthCm, 0.f, BSLogic::WadingModel::MaxDepthCm);
	if (WaterDepth > 40.f && bCrouchWanted)
	{
		bCrouchWanted = false;
		UnCrouch();
	}
}

bool ABSPlayerCharacter::IsInDarkness() const
{
	return LightSensor->IsInDarkness();
}

float ABSPlayerCharacter::GetDarknessSeconds() const
{
	return LightSensor->GetDarknessSeconds();
}

void ABSPlayerCharacter::HandleInventoryChanged()
{
	// Never the other way round: a script may hand over the light without an inventory item.
	if (Inventory->HasItem(BSPlayerTuning::FlashlightItem)) { Flashlight->SetOwned(true); }
}

void ABSPlayerCharacter::ApplyCreatureHit(float Damage, AActor* Source)
{
	if (!CanBeDamaged() || Health.ApplyDamage(Damage) <= 0.f) { return; }

	double Side = FMath::RandBool() ? 1.0 : -1.0;
	if (Source)
	{
		const FVector ToSource = (Source->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
		const double Across = FVector::DotProduct(ToSource, GetActorRightVector());
		if (FMath::Abs(Across) > 0.15) { Side = Across > 0.0 ? -1.0 : 1.0; }
	}
	HitKick = FVector(-7.0, 9.0 * Side, 10.0 * Side);
	Stamina->Drain(0.25f);
	Interaction->CancelInteraction();
	if (Health.IsDead())
	{
		DeathRollSign = static_cast<float>(Side);
		StopHands();
		Die(Source);
		return;
	}
	PlayHands(EBSPlayerAnim::Recoil);
}

void ABSPlayerCharacter::Die(AActor* Source)
{
	UE_LOG(LogBlindSpot, Log, TEXT("Player died (%s)."), Source ? *Source->GetName() : TEXT("no source"));
	if (HidePhase != EHidePhase::None)
	{
		if (HidePhase != EHidePhase::Exiting && HidingSpot) { HidingSpot->Exit(this); }
		FinishExitHiding();
	}
	SetInputLocked(true, BSPlayerTuning::DeathLock);
	GetCharacterMovement()->StopMovementImmediately();
	OnPlayerDied.Broadcast();
}

void ABSPlayerCharacter::RestoreHealth(float NewHealth)
{
	const bool bWasDead = Health.IsDead();
	Health.SetValue(NewHealth);
	if (bWasDead && !Health.IsDead())
	{
		DeathAlpha = 0.f;
		SetInputLocked(false, BSPlayerTuning::DeathLock);
		Stamina->ResetStamina();
	}
}

void ABSPlayerCharacter::SetFree(bool bFree)
{
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	bUseControllerRotationYaw = bFree;
	SetActorEnableCollision(bFree);
	Flashlight->SetStowed(!bFree);
	Steps.Reset();
	if (bFree)
	{
		Movement->SetMovementMode(MOVE_Walking);
		SetActorRotation(FRotator(0.0, GetControlRotation().Yaw, 0.0));
		return;
	}
	StopHands();
	Movement->StopMovementImmediately();
	Movement->DisableMovement();
	bRunLatched = false;
	bLeanHeld = false;
	bRunning = false;
}

// ---- hiding

bool ABSPlayerCharacter::IsHidden_BS() const
{
	return HidingSpot && (HidePhase == EHidePhase::Hidden || (HidePhase == EHidePhase::Entering && HideTime > HideDuration * 0.6f));
}

void ABSPlayerCharacter::EnterHiding(ABSHidingSpot* Spot)
{
	if (!Spot || HidePhase != EHidePhase::None || bSeated || Health.IsDead()) { return; }

	Interaction->CancelInteraction();
	HidingSpot = Spot;
	HidePhase = EHidePhase::Entering;
	HideTime = 0.f;
	HideDuration = FMath::Max(0.05f, Spot->TransitionSeconds);
	HideFrom = FTransform(GetControlRotation(), Camera->GetComponentLocation());
	HideEye = HideFrom.GetLocation();
	const FTransform Approach = Spot->GetApproachTransform();
	HideFloorZ = Approach.GetLocation().Z;
	const FVector Inside = Spot->GetHideViewTransform().GetLocation();
	// Pass in front of the opening at a height between start and goal instead of cutting through the side panel.
	HideVia = FVector(Approach.GetLocation().X, Approach.GetLocation().Y, (HideEye.Z + Inside.Z) * 0.5);
	SetFree(false);
	OwnerBody->SetVisibility(false);
	// He is seen climbing in only when there is a clip for it.
	ArmsMesh->SetVisibility(PlayHands(EBSPlayerAnim::LockerHide) > 0.f);
	Spot->Enter(this);
}

void ABSPlayerCharacter::ExitHiding()
{
	if (HidePhase != EHidePhase::Entering && HidePhase != EHidePhase::Hidden) { return; }
	HidePhase = EHidePhase::Exiting;
	HideTime = 0.f;
	StopHands();
	ArmsMesh->SetVisibility(false);
	HideFrom = FTransform(GetControlRotation(), Camera->GetComponentLocation());
	if (!HidingSpot)
	{
		FinishExitHiding();
		return;
	}
	const FVector Exit = HidingSpot->GetExitTransform().GetLocation();
	HideVia = FVector(Exit.X, Exit.Y, (HideFrom.GetLocation().Z + Exit.Z + EyeHeight) * 0.5);
	HidingSpot->SetPeek(0.f);
	HidingSpot->Exit(this);
}

void ABSPlayerCharacter::FinishExitHiding()
{
	const float HalfHeight = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	if (HidingSpot)
	{
		const FVector Floor = HidingSpot->GetExitTransform().GetLocation();
		SetActorLocation(Floor + FVector(0.0, 0.0, HalfHeight + 2.0), false, nullptr, ETeleportType::TeleportPhysics);
	}
	HidingSpot = nullptr;
	HidePhase = EHidePhase::None;
	SetFree(true);
	OwnerBody->SetVisibility(true);
	ArmsMesh->SetVisibility(true);
}

void ABSPlayerCharacter::UpdateHiding(float DeltaSeconds)
{
	if (!IsValid(HidingSpot))
	{
		FinishExitHiding();
		return;
	}
	HideTime += DeltaSeconds;
	const double T = FMath::SmoothStep(0.0, 1.0, static_cast<double>(FMath::Clamp(HideTime / HideDuration, 0.f, 1.f)));

	if (HidePhase == EHidePhase::Exiting)
	{
		const FTransform Exit = HidingSpot->GetExitTransform();
		const FVector Eye = Exit.GetLocation() + FVector(0.0, 0.0, EyeHeight + 2.f);
		HideEye = BSPlayerTuning::Bezier(HideFrom.GetLocation(), HideVia, Eye, T);
		if (HideTime >= HideDuration) { FinishExitHiding(); }
		return;
	}

	const FTransform View = HidingSpot->GetHideViewTransform();
	if (HidePhase == EHidePhase::Entering)
	{
		HideEye = BSPlayerTuning::Bezier(HideFrom.GetLocation(), HideVia, View.GetLocation(), T);
		if (AController* MyController = GetController())
		{
			FRotator Rotation = FQuat::Slerp(HideFrom.GetRotation(), View.GetRotation(), T).Rotator();
			Rotation.Roll = 0.0;
			MyController->SetControlRotation(Rotation);
		}
		if (HideTime >= HideDuration)
		{
			HidePhase = EHidePhase::Hidden;
			StopHands();
			ArmsMesh->SetVisibility(false);
		}
	}
	else
	{
		HideEye = View.GetLocation();
		HidingSpot->SetPeek(CanAct() && (bLeanHeld || MoveInput.Y > 0.3) ? 1.f : 0.f);
	}
	const double HalfHeight = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	SetActorLocationAndRotation(FVector(HideEye.X, HideEye.Y, HideFloorZ + HalfHeight), FRotator(0.0, View.Rotator().Yaw, 0.0),
		false, nullptr, ETeleportType::TeleportPhysics);
}

// ---- seat

void ABSPlayerCharacter::SetSeated(bool bNewSeated, USceneComponent* Seat)
{
	if (bNewSeated == bSeated || (bNewSeated && (!Seat || HidePhase != EHidePhase::None))) { return; }

	Interaction->CancelInteraction();
	if (bNewSeated)
	{
		if (bCrouchWanted)
		{
			bCrouchWanted = false;
			UnCrouch();
		}
		bSeated = true;
		SeatComponent = Seat;
		SetFree(false);
		AttachToComponent(Seat, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		SetActorRelativeLocation(FVector(0.0, 0.0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() - StandEyeHeight));
		LastSeatRotation = Seat->GetComponentRotation();
		if (AController* MyController = GetController()) { MyController->SetControlRotation(FRotator(LastSeatRotation.Pitch, LastSeatRotation.Yaw, 0.0)); }
		return;
	}

	const USceneComponent* OldSeat = SeatComponent;
	bSeated = false;
	SeatComponent = nullptr;
	DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
	LeaveSeat(OldSeat);
	SetFree(true);
}

void ABSPlayerCharacter::LeaveSeat(const USceneComponent* Seat)
{
	if (!Seat) { return; }
	const FRotator SeatYaw(0.0, Seat->GetComponentRotation().Yaw, 0.0);
	const FVector Eye = Seat->GetComponentLocation();
	const float HalfHeight = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const float Radius = GetCapsuleComponent()->GetScaledCapsuleRadius();
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(BSLeaveSeat), false, this);

	// Driver door first (left-hand drive), then the other side, then behind the car.
	for (const FVector& Side : { FVector(10.0, -125.0, 0.0), FVector(-40.0, -160.0, 0.0), FVector(10.0, 200.0, 0.0), FVector(-380.0, 0.0, 0.0) })
	{
		const FVector Above = Eye + SeatYaw.RotateVector(Side) + FVector(0.0, 0.0, 60.0);
		FHitResult Floor;
		if (!GetWorld()->LineTraceSingleByChannel(Floor, Above, Above - FVector(0.0, 0.0, 400.0), ECC_Pawn, Params)) { continue; }
		const FVector Spot = Floor.ImpactPoint + FVector(0.0, 0.0, HalfHeight + 3.0);
		if (!GetWorld()->OverlapBlockingTestByChannel(Spot, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Radius, HalfHeight), Params))
		{
			SetActorLocationAndRotation(Spot, SeatYaw, false, nullptr, ETeleportType::TeleportPhysics);
			return;
		}
	}
	UE_LOG(LogBlindSpot, Warning, TEXT("No free place beside the seat; the caller must place the player."));
	SetActorRotation(SeatYaw);
}

void ABSPlayerCharacter::UpdateSeat()
{
	if (!IsValid(SeatComponent))
	{
		SetSeated(false, nullptr);
		return;
	}
	// The view turns with the car.
	const FRotator Seat = SeatComponent->GetComponentRotation();
	const FRotator Delta = (Seat - LastSeatRotation).GetNormalized();
	LastSeatRotation = Seat;
	if (AController* MyController = GetController(); MyController && !Delta.IsNearlyZero())
	{
		FRotator View = MyController->GetControlRotation().GetNormalized();
		View.Yaw += Delta.Yaw;
		View.Pitch = FMath::Clamp(View.Pitch + Delta.Pitch, -80.0, 80.0);
		MyController->SetControlRotation(View);
	}
}

void ABSPlayerCharacter::GetOwnedGameplayTags(FGameplayTagContainer& TagContainer) const
{
	if (bRunning) { TagContainer.AddTag(BSTags::State_Player_Running); }
	if (bCrouched) { TagContainer.AddTag(BSTags::State_Player_Crouching); }
	if (IsHidden_BS()) { TagContainer.AddTag(BSTags::State_Player_Hidden); }
	if (bSeated) { TagContainer.AddTag(BSTags::State_Player_Seated); }
	if (WaterDepth > BSLogic::WadingModel::FilmDepthCm) { TagContainer.AddTag(BSTags::State_Player_Wading); }
	if (IsInDarkness()) { TagContainer.AddTag(BSTags::State_Player_InDarkness); }
	if (Health.GetInjury01() > 0.f) { TagContainer.AddTag(BSTags::State_Player_Injured); }
	if (IsInputLocked()) { TagContainer.AddTag(BSTags::State_Player_InputLocked); }
	if (Health.IsDead()) { TagContainer.AddTag(BSTags::State_Player_Dead); }
}

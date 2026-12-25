#pragma once

#include "CoreMinimal.h"
#include "Core/BSTypes.h"
#include "Core/Logic/HeadBobModel.h"
#include "Core/Logic/HealthModel.h"
#include "Core/Logic/LookBackTracker.h"
#include "GameFramework/Character.h"
#include "GameplayTagAssetInterface.h"
#include "Player/BSPlayerAnimInstance.h"
#include "BSPlayerCharacter.generated.h"

class ABSHidingSpot;
class UBSFlashlightComponent;
class UBSInputConfig;
class UBSInteractionComponent;
class UBSInventoryComponent;
class UBSLightSensorComponent;
class UBSRealityComponent;
class UBSStaminaComponent;
class UBSVitalsAudioComponent;
class UCameraComponent;
class USkeletalMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;
struct FBSUserSettings;
struct FInputActionValue;

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FBSPlayerDied);

/**
 * Aras. The camera is placed every frame after movement from: eye height above the feet, stair smoothing, gait, lean,
 * hiding or seat transform. Then a sweep keeps it out of walls.
 */
UCLASS()
class BLINDSPOT_API ABSPlayerCharacter : public ACharacter, public IGameplayTagAssetInterface
{
	GENERATED_BODY()
public:
	ABSPlayerCharacter(const FObjectInitializer& ObjectInitializer);

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual void OnStartCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust) override;
	virtual void OnEndCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust) override;
	virtual void Landed(const FHitResult& Hit) override;
	virtual void TeleportSucceeded(bool bIsATest) override;
	virtual FVector GetPawnViewLocation() const override;
	virtual void GetOwnedGameplayTags(FGameplayTagContainer& TagContainer) const override;

	UFUNCTION(BlueprintPure, Category = "Player") UBSInteractionComponent* GetInteraction() const { return Interaction; }
	UFUNCTION(BlueprintPure, Category = "Player") UBSInventoryComponent* GetInventory() const { return Inventory; }
	UFUNCTION(BlueprintPure, Category = "Player") UBSFlashlightComponent* GetFlashlight() const { return Flashlight; }
	UFUNCTION(BlueprintPure, Category = "Player") UBSStaminaComponent* GetStamina() const { return Stamina; }
	UFUNCTION(BlueprintPure, Category = "Player") UBSRealityComponent* GetReality() const { return Reality; }
	UFUNCTION(BlueprintPure, Category = "Player") UCameraComponent* GetCamera() const { return Camera; }
	USkeletalMeshComponent* GetArmsMesh() const { return ArmsMesh; }

	// Movement
	UFUNCTION(BlueprintPure, Category = "Player") bool IsRunning() const { return bRunning; }
	/** Crouched and slow enough not to be heard. */
	UFUNCTION(BlueprintPure, Category = "Player") bool IsCrouchedQuiet() const;
	/** Share of the walking time of the last minute or so that was spent running, 0..1. */
	UFUNCTION(BlueprintPure, Category = "Player") float GetRunFraction() const { return RunFraction; }
	/** 0 = dry. Up to 60 cm slows movement and makes steps louder. Set by water volumes; reset it to 0 on leaving. */
	UFUNCTION(BlueprintCallable, Category = "Player") void SetWaterDepth(float DepthCm);
	UFUNCTION(BlueprintPure, Category = "Player") float GetWaterDepth() const { return WaterDepth; }
	UFUNCTION(BlueprintPure, Category = "Player") float GetLeanAlpha() const { return LeanAlpha; }

	// Health
	UFUNCTION(BlueprintPure, Category = "Player") float GetHealth() const { return Health.GetValue(); }
	UFUNCTION(BlueprintCallable, Category = "Player") void ApplyCreatureHit(float Damage, AActor* Source);
	/** Save games, medicine, cheats. Also brings a dead player back. */
	UFUNCTION(BlueprintCallable, Category = "Player") void RestoreHealth(float NewHealth);
	UPROPERTY(BlueprintAssignable, Category = "Player") FBSPlayerDied OnPlayerDied;

	// Input
	/** Input is locked while any reason is set. Pause and menus keep working. */
	UFUNCTION(BlueprintCallable, Category = "Player") void SetInputLocked(bool bLocked, FName Reason);
	UFUNCTION(BlueprintPure, Category = "Player") bool IsInputLocked() const { return InputLocks.Num() > 0; }

	// Seat
	/** Seat = the eye point of the seated player, +X forward. The player moves with it and can look around. */
	UFUNCTION(BlueprintCallable, Category = "Player") void SetSeated(bool bNewSeated, USceneComponent* Seat);
	UFUNCTION(BlueprintPure, Category = "Player") bool IsSeated() const { return bSeated; }

	// Hiding
	UFUNCTION(BlueprintCallable, Category = "Player") void EnterHiding(ABSHidingSpot* Spot);
	UFUNCTION(BlueprintCallable, Category = "Player") void ExitHiding();
	UFUNCTION(BlueprintPure, Category = "Player") ABSHidingSpot* GetHidingSpot() const { return HidingSpot; }
	/** True once most of the way in; false as soon as the player starts to get out. */
	UFUNCTION(BlueprintPure, Category = "Player") bool IsHidden_BS() const;

	// Behaviour read by the horror director
	UFUNCTION(BlueprintPure, Category = "Player") float GetSecondsSinceLookBack() const { return LookBack.GetSecondsSinceLookBack(); }
	UFUNCTION(BlueprintPure, Category = "Player") float GetLookBackRate() const { return LookBack.GetRatePerMinute(); }
	UFUNCTION(BlueprintPure, Category = "Player") bool IsInDarkness() const;
	UFUNCTION(BlueprintPure, Category = "Player") float GetDarknessSeconds() const;
	/** 0..1, smoothed; from tension, injury and long darkness. */
	UFUNCTION(BlueprintPure, Category = "Player") float GetFear01() const { return Fear; }

	/** Tab: he looks down at the bag and the left hand reaches for it. */
	void SetBagGesture(bool bActive) { bBagGesture = bActive; }

	/**
	 * Plays an arm clip once. Returns its length, 0 when the clip is missing; the hands are then posed by code as before.
	 * Held appears in the left hand (bone prop_l). With TakenFrom it lies where that actor is until the hand has closed.
	 * Grips on doors and drawers stay closed at the end until ReleaseHands.
	 */
	float PlayHands(EBSPlayerAnim Anim, UStaticMesh* Held = nullptr, const AActor* TakenFrom = nullptr);
	void ReleaseHands() { bHandsHeld = false; }
	void StopHands();
	EBSPlayerAnim GetHandAction() const { return HandAction; }

	/** Pose input for the body and arms, with live hand targets. */
	UFUNCTION(BlueprintPure, Category = "Player") FBSPlayerAnimState MakeAnimState() const;

protected:
	UPROPERTY(EditAnywhere, Category = "Movement") float WalkSpeed = 172.f;
	UPROPERTY(EditAnywhere, Category = "Movement") float RunSpeed = 405.f;
	UPROPERTY(EditAnywhere, Category = "Movement") float CrouchSpeed = 82.f;
	UPROPERTY(EditAnywhere, Category = "Camera") float StandEyeHeight = 160.f;
	UPROPERTY(EditAnywhere, Category = "Camera") float CrouchEyeHeight = 98.f;
	UPROPERTY(EditAnywhere, Category = "Camera") float LeanDistance = 44.f;
	UPROPERTY(EditAnywhere, Category = "Camera") float LeanRoll = 11.f;
	UPROPERTY(EditAnywhere, Category = "Camera") float FocusFovScale = 0.68f;
	/** Degrees per mouse count at sensitivity 1. */
	UPROPERTY(EditAnywhere, Category = "Camera") float MouseDegrees = 0.1f;
	UPROPERTY(EditAnywhere, Category = "Camera") float StickDegreesPerSecond = 150.f;
	UPROPERTY(EditAnywhere, Category = "Camera") float CameraRadius = 11.f;

private:
	enum class EHidePhase : uint8 { None, Entering, Hidden, Exiting };

	// Input handlers
	void InputMove(const FInputActionValue& Value);
	void InputMoveEnd(const FInputActionValue& Value);
	void InputLook(const FInputActionValue& Value);
	void InputLookStick(const FInputActionValue& Value);
	void InputRunStart();
	void InputRunEnd();
	void InputCrouchStart();
	void InputCrouchEnd();
	void InputInteractStart();
	void InputInteractEnd();
	void InputUseStart();
	void InputUseEnd();
	void InputFlashlight();
	void InputBattery();
	void InputLeanStart() { bLeanHeld = !IsInputLocked(); }
	void InputLeanEnd() { bLeanHeld = false; }
	void InputFocusStart() { bFocusHeld = !IsInputLocked(); }
	void InputFocusEnd() { bFocusHeld = false; }
	void ReleaseHeldInput();
	void ApplyLook(const FVector2D& Degrees);
	const UBSInputConfig* GetInputConfig() const;

	// Per frame
	void UpdateMovement(float DeltaSeconds);
	void UpdateHiding(float DeltaSeconds);
	void UpdateSeat();
	void UpdateCamera(float DeltaSeconds);
	void UpdateHands(float DeltaSeconds);
	void UpdateHandAction(float DeltaSeconds);
	float GetHandClipSeconds(EBSPlayerAnim Anim) const;
	void UpdateFeedback(float DeltaSeconds);
	void UpdateBehaviour(float DeltaSeconds);

	void HandleFootPlant(bool bLeftFoot, float Strength);
	void Die(AActor* Source);
	void FinishExitHiding();
	void LeaveSeat(const USceneComponent* Seat);
	void SetFree(bool bFree);
	void LoadMeshes();
	UFUNCTION() void HandleInventoryChanged();

	float GetUserHeadBob() const;
	float GetUserCameraShake() const;
	/** Null only while the game instance is being torn down. */
	const FBSUserSettings* GetSettings() const;
	FVector GetFeetLocation() const;
	bool CanAct() const { return !IsInputLocked() && !Health.IsDead(); }
	bool IsFree() const { return !bSeated && HidePhase == EHidePhase::None; }

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UCameraComponent> Camera;
	/** Seen only by the player when looking down; no head. GetMesh() is what everything else sees and what casts the shadow. */
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USkeletalMeshComponent> OwnerBody;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USkeletalMeshComponent> HeadMesh;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USkeletalMeshComponent> ArmsMesh;
	/** What the left hand holds during a clip. */
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> HeldMesh;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UBSInteractionComponent> Interaction;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UBSInventoryComponent> Inventory;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UBSFlashlightComponent> Flashlight;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UBSStaminaComponent> Stamina;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UBSRealityComponent> Reality;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UBSVitalsAudioComponent> Vitals;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UBSLightSensorComponent> LightSensor;

	UPROPERTY(Transient) TObjectPtr<ABSHidingSpot> HidingSpot;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> SeatComponent;

	BSLogic::HealthModel Health;
	BSLogic::HeadBobModel Gait;
	BSLogic::HeadBobOutput GaitOutput;
	BSLogic::StepSmoother Steps;
	BSLogic::LookBackTracker LookBack;

	TSet<FName> InputLocks;
	FVector2D MoveInput = FVector2D::ZeroVector;
	FVector2D LookRate = FVector2D::ZeroVector;
	FVector2D LookThisFrame = FVector2D::ZeroVector;

	// Movement state
	float SpeedLimit = 0.f;
	float RunAlpha = 0.f;
	float CrouchAlpha = 0.f;
	float LeanAlpha = 0.f;
	float WaterDepth = 0.f;
	float RunFraction = 0.f;
	double RunPressTime = 0.0;
	double CrouchPressTime = 0.0;
	double UsePressTime = 0.0;
	bool bRunHeld = false;
	bool bRunLatched = false;
	bool bRunning = false;
	bool bCrouchWanted = false;
	bool bStoodUpOnPress = false;
	bool bCrouched = false;
	bool bLeanHeld = false;
	bool bFocusHeld = false;
	bool bThrowCharging = false;
	bool bBagGesture = false;

	// Camera state
	float EyeHeight = 160.f;
	float EyeVelocity = 0.f;
	float StepOffset = 0.f;
	float BagAlpha = 0.f;
	float FocusAlpha = 0.f;
	float LandingDip = 0.f;
	float DeathAlpha = 0.f;
	FVector HitKick = FVector::ZeroVector;   // pitch, yaw, roll in degrees
	float DeathRollSign = 1.f;

	// Hiding
	EHidePhase HidePhase = EHidePhase::None;
	float HideTime = 0.f;
	float HideDuration = 0.75f;
	FTransform HideFrom;
	FVector HideVia = FVector::ZeroVector;
	FVector HideEye = FVector::ZeroVector;
	double HideFloorZ = 0.0;

	// Seat
	FRotator LastSeatRotation = FRotator::ZeroRotator;
	bool bSeated = false;

	// Hands
	FBSHandIK Hands;
	double HandReachUntil = 0.0;
	EBSPlayerAnim HandAction = EBSPlayerAnim::None;
	int32 HandSerial = 0;
	float HandTime = 0.f;
	float HandSeconds = 0.f;
	bool bHandsHeld = false;
	/** Until then the held thing lies at its place in the world. */
	float HandClosesAt = 0.f;
	FTransform HeldFrom;
	FVector HandSway = FVector::ZeroVector;
	float WallProximity = 0.f;

	float Fear = 0.f;
};

#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "Core/Logic/BatteryModel.h"
#include "BSFlashlightComponent.generated.h"

class UCameraComponent;
class UMaterialInstanceDynamic;
class USpotLightComponent;
class UStaticMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FBSBatteryChanged, float, Charge01);

/**
 * Hand-held torch in the right hand: a shadowed hot core plus a soft spill, lagging slightly behind the view.
 * Attach to the first-person camera.
 */
UCLASS(ClassGroup = (BlindSpot))
class BLINDSPOT_API UBSFlashlightComponent : public USceneComponent
{
	GENERATED_BODY()
public:
	UBSFlashlightComponent();

	UFUNCTION(BlueprintCallable, Category = "Flashlight") void SetOwned(bool bNewOwned);
	UFUNCTION(BlueprintPure, Category = "Flashlight") bool IsOwned() const { return bOwned; }
	UFUNCTION(BlueprintCallable, Category = "Flashlight") void Toggle();
	UFUNCTION(BlueprintCallable, Category = "Flashlight") void SetOn(bool bNewOn);
	UFUNCTION(BlueprintPure, Category = "Flashlight") bool IsOn() const { return bOn; }
	UFUNCTION(BlueprintPure, Category = "Flashlight") float GetBattery01() const { return Battery.GetCharge01(); }
	/** Swaps in one Battery from the owner's inventory. False when there is none or the current one is nearly full.
	 *  Seconds = length of the hand animation, 0 = ReloadSeconds. */
	UFUNCTION(BlueprintCallable, Category = "Flashlight") bool ReloadBattery(float Seconds = 0.f);
	UFUNCTION(BlueprintPure, Category = "Flashlight") bool IsReloading() const { return ReloadLeft > 0.f; }
	UFUNCTION(BlueprintCallable, Category = "Flashlight") void TriggerMalfunction(float Seconds);
	/** For save games and cheats. */
	UFUNCTION(BlueprintCallable, Category = "Flashlight") void SetBattery01(float Charge01);

	UFUNCTION(BlueprintPure, Category = "Flashlight") FVector GetBeamOrigin() const;
	UFUNCTION(BlueprintPure, Category = "Flashlight") FVector GetBeamDirection() const;
	/** True when the visible part of the beam reaches the actor. Traces; do not call every frame for many actors. */
	UFUNCTION(BlueprintPure, Category = "Flashlight") bool IsIlluminating(const AActor* Actor) const;
	/** 0..1 brightness on screen right now: battery, flicker and malfunction. 0 when off. */
	UFUNCTION(BlueprintPure, Category = "Flashlight") float GetOutput01() const { return Output; }

	/** The hand follows gait; set by the character each frame, in camera space (cm, degrees). */
	void SetHandMotion(const FVector& Offset, const FRotator& Rotation);
	/** Stowed while hiding or seated: light off without changing the owned / on state. */
	void SetStowed(bool bNewStowed);
	/** Skip the follow lag once, after a cut or teleport. */
	void SnapToCamera() { bSnap = true; }
	/** World transform of the grip for the right-hand IK. */
	FTransform GetGripTransform() const;
	/** From now on the visible torch sits in the hand; the hand is brought to the beam. */
	void HoldInHand(USceneComponent* Arms, FName Socket, const FTransform& TorchInSocket);

	UPROPERTY(BlueprintAssignable, Category = "Flashlight") FBSBatteryChanged OnBatteryChanged;

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

protected:
	/** Peak intensity of the hot core for a map with exposure EV100 -1..2; matched to other maps at runtime. */
	UPROPERTY(EditAnywhere, Category = "Flashlight|Beam") float CoreCandela = 95.f;
	UPROPERTY(EditAnywhere, Category = "Flashlight|Beam") float SpillCandela = 10.f;
	UPROPERTY(EditAnywhere, Category = "Flashlight|Beam") float CoreInnerAngle = 4.f;
	UPROPERTY(EditAnywhere, Category = "Flashlight|Beam") float CoreOuterAngle = 15.f;
	UPROPERTY(EditAnywhere, Category = "Flashlight|Beam") float SpillInnerAngle = 12.f;
	UPROPERTY(EditAnywhere, Category = "Flashlight|Beam") float SpillOuterAngle = 40.f;
	UPROPERTY(EditAnywhere, Category = "Flashlight|Beam") float Range = 2600.f;
	UPROPERTY(EditAnywhere, Category = "Flashlight|Beam") float FullTemperature = 3200.f;
	/** Reached only at zero output; just before the battery dies the beam has about 2260 K. */
	UPROPERTY(EditAnywhere, Category = "Flashlight|Beam") float DyingTemperature = 2000.f;
	/** Right hand, relative to the camera. */
	UPROPERTY(EditAnywhere, Category = "Flashlight|Hand") FVector HandOffset = FVector(26.f, 15.f, -17.f);
	UPROPERTY(EditAnywhere, Category = "Flashlight|Hand") float FollowRate = 13.f;
	UPROPERTY(EditAnywhere, Category = "Flashlight|Hand") float MaxLagDegrees = 9.f;
	/** Inside this distance the beam is dimmed, as an eye would adapt, instead of burning out the wall. */
	UPROPERTY(EditAnywhere, Category = "Flashlight|Beam") float NearWallDistance = 350.f;
	UPROPERTY(EditAnywhere, Category = "Flashlight|Battery") float ReloadSeconds = 1.7f;

private:
	USpotLightComponent* CreateLight(FName Name, float Inner, float Outer, float Radius, float Volumetric);
	void LoadMesh();
	void UpdateTransform(float DeltaTime);
	void UpdateLights();
	void RefreshVisibility();
	void PlayCue(FName Cue) const;

	UPROPERTY(Transient) TObjectPtr<USpotLightComponent> CoreLight;
	UPROPERTY(Transient) TObjectPtr<USpotLightComponent> SpillLight;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> MeshComponent;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> WorldMesh;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> LensMaterial;

	BSLogic::BatteryModel Battery;
	FVector HandMotion = FVector::ZeroVector;
	FRotator HandRotation = FRotator::ZeroRotator;
	FQuat BeamRotation = FQuat::Identity;
	float HitDistance = 600.f;
	float ConvergeDistance = 600.f;
	float Output = 0.f;
	float ExposureScale = 1.f;
	float ReloadLeft = 0.f;
	float ReloadLength = 1.f;
	FVector MeshOffset = FVector::ZeroVector;
	float LastBroadcast = -1.f;
	bool bOwned = false;
	bool bOn = false;
	bool bStowed = false;
	bool bSnap = true;
};

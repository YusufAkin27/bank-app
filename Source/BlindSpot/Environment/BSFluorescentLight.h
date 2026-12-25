#pragma once

#include "CoreMinimal.h"
#include "Core/BSTypes.h"
#include "Core/Logic/FlickerModel.h"
#include "Interaction/BSSaveableActor.h"
#include "BSFluorescentLight.generated.h"

class UAudioComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class URectLightComponent;
class UStaticMeshComponent;

/**
 * Ceiling lamp on a circuit. Origin at the ceiling mount. Fluorescent tube by default; bCaged turns it into a single
 * warm bulb in a wire cage. Ticks only while the brightness changes or the lamp swings.
 */
UCLASS()
class BLINDSPOT_API ABSFluorescentLight : public ABSSaveableActor
{
	GENERATED_BODY()

public:
	ABSFluorescentLight();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> Mesh;
	/** None = always powered. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName Circuit;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") EBSFlickerMode FlickerMode = EBSFlickerMode::Steady;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot", meta = (Units = "lm")) float Lumens = 1800.f;
	/** Kelvin. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") float Temperature = 4300.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") bool bSwinging = false;

	/** Point light with BulbTemperature instead of the tube. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot|Bulb") bool bCaged = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot|Bulb") float BulbTemperature = 2300.f;

	UPROPERTY(EditAnywhere, Category = "BlindSpot|Light", meta = (Units = "cm")) float AttenuationRadius = 1100.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Light") float VolumetricScattering = 1.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Light") bool bCastShadows = true;
	/** Added to the light's place below the mesh. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Light") FVector LightOffset = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Light") bool bBuzz = true;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Swing", meta = (Units = "deg")) float SwingDegrees = 3.5f;
	/** Length of the suspension; sets the period. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Swing", meta = (Units = "cm")) float SwingLength = 60.f;

	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void SetFlickerMode(EBSFlickerMode NewMode);
	/** Pushes the lamp; it swings and comes to rest. Direction in world space, length = peak angle in degrees. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void Nudge(FVector Push);
	UFUNCTION(BlueprintPure, Category = "BlindSpot") float GetBrightness() const { return Model.GetLevel(); }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;
	/** A lamp of an inactive variant is silent too. */
	virtual void SetActorHiddenInGame(bool bNewHidden) override;
	virtual void CaptureState_Implementation(FBSActorState& OutState) const override;
	virtual void RestoreState_Implementation(const FBSActorState& State) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UFUNCTION()
	void HandleCircuitChanged(FName ChangedCircuit, bool bLive);
	void ConfigureLights();
	void SwitchOn();
	void SwitchOff();
	/** Resume ticking after a constant stretch. */
	void Wake();
	void AdvanceBrightness();
	void ApplyBrightness();
	void UpdateBuzz();
	bool UpdateSwing(float DeltaSeconds);

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> SceneRoot;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> SwingPivot;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> MeshComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URectLightComponent> TubeLight;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UPointLightComponent> BulbLight;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Emissives;
	TArray<float> EmissiveBase;

	BSLogic::FFlickerModel Model;
	TWeakObjectPtr<UAudioComponent> Buzz;
	FTimerHandle PowerTimer;
	FTimerHandle WakeTimer;
	double LastAdvance = 0.0;
	float AppliedLevel = -1.f;
	float BuzzBaseVolume = 1.f;
	/** Degrees and degrees per second about the actor's Y (X part) and X (Y part) axes. */
	FVector2D SwingAngle = FVector2D::ZeroVector;
	FVector2D SwingSpeed = FVector2D::ZeroVector;
	bool bSwingActive = false;
};

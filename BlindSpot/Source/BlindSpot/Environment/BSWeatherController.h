#pragma once

#include "CoreMinimal.h"
#include "Core/Logic/FlickerModel.h"
#include "Core/Logic/LightBlend.h"
#include "Interaction/BSSaveableActor.h"
#include "BSWeatherController.generated.h"

class UDirectionalLightComponent;
class UNiagaraComponent;
class UNiagaraSystem;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FBSLightning, float, DistanceMeters);

/**
 * Rain, wind, moon and lightning of a map. Publishes to MPC_Weather: scalars RainIntensity, WindStrength, WindGust,
 * Wetness, LightningFlash and vectors WindDirection, LightningDirection. Rain sound belongs to the audio module.
 */
UCLASS()
class BLINDSPOT_API ABSWeatherController : public ABSSaveableActor
{
	GENERATED_BODY()

public:
	ABSWeatherController();

	/** 0..1 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") float RainIntensity = 0.7f;
	/** 0..1 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") float WindStrength = 0.5f;
	/** Seconds between two bolts; MaxLightning 0 = only scripted lightning. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot", meta = (Units = "s")) float MinLightning = 25.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot", meta = (Units = "s")) float MaxLightning = 70.f;

	UPROPERTY(EditAnywhere, Category = "BlindSpot|Wind", meta = (Units = "deg")) float WindYaw = 35.f;
	/** Illuminance of a bolt right overhead. This and MoonLux: the default is matched to the exposure of the map, any other value is used as it is. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Lightning", meta = (Units = "lux")) float LightningLux = 18.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Lightning", meta = (Units = "m")) float NearestBolt = 500.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Lightning", meta = (Units = "m")) float FarthestBolt = 3200.f;
	/** Own moon, used only when the map has no directional light. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Moon") bool bProvideMoon = true;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Moon", meta = (Units = "lux")) float MoonLux = 0.3f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Moon") float MoonTemperature = 8800.f;
	/** World rotation of the moonlight; 35 degrees above the horizon gives long window shadows. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Moon") FRotator MoonRotation = FRotator(-35.0, -60.0, 0.0);
	/** Share of the moonlight that passing clouds take away. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Moon", meta = (ClampMin = "0", ClampMax = "1")) float CloudDimming = 0.3f;
	/** Follows the camera. User parameters: RainIntensity, WindX, WindY (cm/s), Covered (1 below a roof). */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Rain") TSoftObjectPtr<UNiagaraSystem> RainSystem;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Rain", meta = (Units = "s")) float RainBlendSeconds = 6.f;

	/** Fires with the flash; the thunder follows after DistanceMeters / 343 seconds. */
	UPROPERTY(BlueprintAssignable, Category = "BlindSpot") FBSLightning OnLightning;

	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void TriggerLightning(float DistanceMeters);
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void SetRainIntensity(float NewIntensity);
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void SetWindStrength(float NewStrength);
	/** Share of the moonlight that heavy clouds let through, 0..1. Lightning is a light of its own and keeps its strength. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void SetMoonShare(float NewShare, float BlendSeconds = 4.f);
	UFUNCTION(BlueprintPure, Category = "BlindSpot") float GetMoonShare() const { return MoonBlend.GetTarget(); }
	/** Rain now, while blending. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot") float GetCurrentRain() const { return CurrentRain; }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void CaptureState_Implementation(FBSActorState& OutState) const override;
	virtual void RestoreState_Implementation(const FBSActorState& State) override;

protected:
	virtual void BeginPlay() override;

private:
	void ScheduleLightning();
	void RandomLightning();
	void PlayThunder(float DistanceMeters) const;
	void UpdateFlash(float DeltaSeconds);
	void UpdateRainEffect();
	void PublishWeather(float Gust) const;

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> SceneRoot;
	float BoltLux = 0.f;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UDirectionalLightComponent> LightningLight;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UDirectionalLightComponent> MoonLight;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UNiagaraComponent> RainEffect;

	/** The light that is dimmed by clouds: the map's or our own. */
	TWeakObjectPtr<UDirectionalLightComponent> Moon;
	BSLogic::FLightningFlash Flash;
	FTimerHandle LightningTimer;
	float MoonBase = 0.f;
	BSLogic::LightBlend MoonBlend;
	float CurrentRain = 0.f;
	float Wetness = 0.f;
	float NoiseTime = 0.f;
};

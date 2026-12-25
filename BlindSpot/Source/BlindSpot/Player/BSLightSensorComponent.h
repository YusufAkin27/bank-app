#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "BSLightSensorComponent.generated.h"

class ULightComponent;

/**
 * Estimates the light falling on the player from the light components themselves: no render readback.
 * Runs four times a second and traces only to lights that would matter.
 */
UCLASS(ClassGroup = (BlindSpot))
class BLINDSPOT_API UBSLightSensorComponent : public UActorComponent
{
	GENERATED_BODY()
public:
	UBSLightSensorComponent();

	/** Direct illuminance at the owner's chest in lux, the owner's own lights excluded. */
	UFUNCTION(BlueprintPure, Category = "Light") float GetLux() const { return Lux; }
	UFUNCTION(BlueprintPure, Category = "Light") bool IsInDarkness() const { return bDark; }
	/** Seconds in uninterrupted darkness; 0 in light. */
	UFUNCTION(BlueprintPure, Category = "Light") float GetDarknessSeconds() const { return DarkSeconds; }

	/** Light the player makes himself (flashlight output) ends darkness as well. */
	void SetOwnLight(float Output01) { OwnLight = Output01; }

	virtual void BeginPlay() override;

protected:
	/** Thresholds for a map with exposure EV100 -1..2: dark is what looks dark on screen. */
	UPROPERTY(EditAnywhere, Category = "Light") float DarkBelowLux = 0.25f;
	UPROPERTY(EditAnywhere, Category = "Light") float LitAboveLux = 0.45f;

private:
	void Sample();
	void RefreshLights();
	float IlluminanceFrom(const ULightComponent& Light, const FVector& Point) const;
	bool IsBlocked(const FVector& Point, const FVector& LightPosition) const;

	TArray<TWeakObjectPtr<ULightComponent>> Lights;
	FTimerHandle SampleTimer;
	double NextRefresh = 0.0;
	float Lux = 0.f;
	float LuxScale = 1.f;
	float DarkSeconds = 0.f;
	float OwnLight = 0.f;
	bool bDark = false;
};

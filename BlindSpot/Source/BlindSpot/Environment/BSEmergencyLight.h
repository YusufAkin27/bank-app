#pragma once

#include "CoreMinimal.h"
#include "Interaction/BSSaveableActor.h"
#include "BSEmergencyLight.generated.h"

class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMeshComponent;

/** Battery lamp that comes on when its circuit fails, or a small lamp that is always on. */
UCLASS()
class BLINDSPOT_API ABSEmergencyLight : public ABSSaveableActor
{
	GENERATED_BODY()

public:
	ABSEmergencyLight();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> Mesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName Circuit;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot", meta = (Units = "lm")) float Lumens = 90.f;

	/** Lit whatever the circuit does (the red lamp at the end of the ward corridor). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") bool bAlwaysOn = false;
	/** Used unless bCaged. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Light") FLinearColor LightColor = FLinearColor(1.f, 0.045f, 0.02f);
	/** Warm bulb in a wire cage: BulbTemperature replaces LightColor. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Light") bool bCaged = false;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Light") float BulbTemperature = 2300.f;
	/** Added to the light's place at the centre of the mesh. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Light") FVector LightOffset = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Light", meta = (Units = "cm")) float AttenuationRadius = 900.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Light") float VolumetricScattering = 1.5f;
	/** Relay delay after the supply fails. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Light", meta = (Units = "s")) float SwitchDelay = 0.8f;

	UFUNCTION(BlueprintPure, Category = "BlindSpot") bool IsLit() const { return bLit; }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void HandleCircuitChanged(FName ChangedCircuit, bool bPowered);
	void LightUp();
	void GoDark();
	void ApplyLevel();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> MeshComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UPointLightComponent> Light;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Emissives;
	TArray<float> EmissiveBase;
	FTimerHandle SwitchTimer;
	float Level = 0.f;
	bool bLit = false;
};

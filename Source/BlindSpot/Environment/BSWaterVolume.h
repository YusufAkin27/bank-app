#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "BSWaterVolume.generated.h"

class ACharacter;
class UBoxComponent;
class UMaterialInterface;
class UNiagaraSystem;
class UStaticMesh;
class UStaticMeshComponent;

/**
 * Standing water in a flooded room. The origin is the centre of the room on its lowest floor; the surface lies
 * DepthCm above it. The player gets the depth at the feet, so walking down a stair into the water deepens it.
 */
UCLASS()
class BLINDSPOT_API ABSWaterVolume : public AActor
{
	GENERATED_BODY()

public:
	ABSWaterVolume();

	/** Half size; only X and Y are used. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FVector Extent = FVector(500.0, 500.0, 50.0);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot", meta = (Units = "cm", ClampMin = "1")) float DepthCm = 50.f;
	/** Flat mesh stretched over the extent; the engine plane when empty. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> SurfaceMesh;
	/** User parameter "Strength" (float, 0..1). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UNiagaraSystem> RippleSystem;

	/** Replaces the mesh's own material. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Water") TSoftObjectPtr<UMaterialInterface> SurfaceMaterial;
	/** Seconds between drops from the ceiling; MaxDripInterval 0 = none. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Water", meta = (Units = "s")) float MinDripInterval = 0.8f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Water", meta = (Units = "s")) float MaxDripInterval = 3.5f;
	/** Fixed leaks in the actor's frame; random places when empty. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Water") TArray<FVector> DripPoints;
	/** One-shot cue for a single drop, optional. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Water") FName DripCue;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Water", meta = (Units = "cm")) float StrideCm = 50.f;

	UFUNCTION(BlueprintPure, Category = "BlindSpot") float GetSurfaceZ() const;
	/** Raises or lowers the surface at runtime; cheap enough to call every frame. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void SetDepth(float Cm);
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void SpawnRipple(FVector Location, float Strength01);

	virtual void OnConstruction(const FTransform& Transform) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UFUNCTION()
	void HandleBegin(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);
	UFUNCTION()
	void HandleEnd(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex);
	void ApplyDepth();
	void AddWader(AActor* Actor);
	void UpdateWaders();
	void ScheduleDrip();
	void Drip();

	struct FWader
	{
		TWeakObjectPtr<ACharacter> Character;
		FVector LastRipple = FVector::ZeroVector;
	};

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> SceneRoot;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UBoxComponent> Volume;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> Surface;
	UPROPERTY() TObjectPtr<UStaticMesh> FallbackPlane;
	UPROPERTY(Transient) TObjectPtr<UNiagaraSystem> LoadedRipple;
	TArray<FWader> Waders;
	FTimerHandle WadeTimer;
	FTimerHandle DripTimer;
};

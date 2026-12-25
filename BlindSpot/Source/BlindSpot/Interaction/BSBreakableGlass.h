#pragma once

#include "CoreMinimal.h"
#include "Interaction/BSSaveableActor.h"
#include "BSBreakableGlass.generated.h"

class ABSBreakableGlass;
class UMaterialInterface;
class UNiagaraSystem;
class UPrimitiveComponent;
class UStaticMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FBSGlassBroken, ABSBreakableGlass*, Glass);

/** Pane that shatters when hit hard enough. Shards are simulated briefly, then removed. */
UCLASS()
class BLINDSPOT_API ABSBreakableGlass : public ABSSaveableActor
{
	GENERATED_BODY()

public:
	ABSBreakableGlass();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> Mesh;
	/** kg cm/s. A 0.5 kg bottle thrown at full strength delivers about 500. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") float BreakImpulse = 260.f;
	/** Jagged remains in the frame, optional. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Glass") TSoftObjectPtr<UStaticMesh> BrokenMesh;
	/** One shard; without it thin engine cubes with the pane's material are used. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Glass") TSoftObjectPtr<UStaticMesh> ShardMesh;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Glass") TSoftObjectPtr<UNiagaraSystem> BreakEffect;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Glass", meta = (ClampMin = "0", ClampMax = "40")) int32 ShardCount = 16;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Glass", meta = (Units = "s")) float ShardLifetime = 14.f;

	UPROPERTY(BlueprintAssignable, Category = "BlindSpot") FBSGlassBroken OnBroken;

	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void Break(FVector Origin, FVector Impulse, AActor* Source);
	UFUNCTION(BlueprintPure, Category = "BlindSpot") bool IsBroken() const { return bBroken; }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual float TakeDamage(float DamageAmount, const FDamageEvent& DamageEvent, AController* EventInstigator, AActor* DamageCauser) override;
	virtual void CaptureState_Implementation(FBSActorState& OutState) const override;
	virtual void RestoreState_Implementation(const FBSActorState& State) override;

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void HandleHit(UPrimitiveComponent* HitComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit);
	void ShowBroken();
	void SpawnShards(const FVector& Origin, const FVector& Impulse);
	void ClearShards();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> MeshComponent;
	/** Used when no shard mesh is set. */
	UPROPERTY() TObjectPtr<UStaticMesh> FallbackShard;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Shards;
	FTimerHandle ShardTimer;
	bool bBroken = false;
};

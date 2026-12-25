#pragma once

#include "CoreMinimal.h"
#include "Interaction/BSInteractableActor.h"
#include "BSPhysicsProp.generated.h"

class UPrimitiveComponent;
class UStaticMeshComponent;

/** Simulated object. Impacts play the surface's sound and make noise the creature can hear. */
UCLASS()
class BLINDSPOT_API ABSPhysicsProp : public ABSInteractableActor
{
	GENERATED_BODY()

public:
	ABSPhysicsProp();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> Mesh;
	/** 0 = computed from the collision volume. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot", meta = (Units = "kg", ClampMin = "0")) float MassKg = 2.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") EBSSurface Surface = EBSSurface::Wood;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") bool bCarryable = true;

	UPrimitiveComponent* GetBody() const;
	/** Called by the interaction component. */
	void NotifyCarried(bool bCarried, APawn* Carrier);
	bool IsCarried() const { return bIsCarried; }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual bool CanInteract_Implementation(APawn* InstigatorPawn) const override;
	virtual void BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit) override;
	virtual void CaptureState_Implementation(FBSActorState& OutState) const override;
	virtual void RestoreState_Implementation(const FBSActorState& State) override;

protected:
	virtual void BeginPlay() override;
	virtual FName ResolvePromptKey(const APawn* InstigatorPawn) const override;

private:
	UFUNCTION()
	void HandleHit(UPrimitiveComponent* HitComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit);
	void EndThrowerGrace();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> MeshComponent;

	/** Noise is attributed to whoever moved the prop last. */
	TWeakObjectPtr<APawn> LastCarrier;
	FTransform InitialTransform;
	FTimerHandle GraceTimer;
	double NextImpactTime = 0.0;
	bool bIsCarried = false;
};

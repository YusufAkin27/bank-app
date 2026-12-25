#pragma once

#include "CoreMinimal.h"
#include "Interaction/BSInteractableActor.h"
#include "BSSwitchActor.generated.h"

class ABSSwitchActor;
class UStaticMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FBSSwitched, ABSSwitchActor*, Switch, bool, bOn);

/** Wall switch: turns a circuit's lamps on and off but cannot replace a missing supply. */
UCLASS()
class BLINDSPOT_API ABSSwitchActor : public ABSInteractableActor
{
	GENERATED_BODY()

public:
	ABSSwitchActor();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> Mesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName Circuit;
	/** Story flag set to 1 when on, 0 when off. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName SetFlag;
	/** Moving part, pivot at its axle, placed at the root. Optional. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Switch") TSoftObjectPtr<UStaticMesh> LeverMesh;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Switch", meta = (Units = "deg")) float LeverAngle = 24.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Switch") bool bStartOn = true;
	/** A main breaker switches the supply itself. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Switch") bool bMainBreaker = false;

	UPROPERTY(BlueprintAssignable, Category = "BlindSpot") FBSSwitched OnSwitched;

	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void SetOn(bool bNewOn);
	UFUNCTION(BlueprintPure, Category = "BlindSpot") bool IsOn() const { return bOn; }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit) override;
	virtual bool GetHandTarget_Implementation(FTransform& OutTransform) const override;
	virtual void CaptureState_Implementation(FBSActorState& OutState) const override;
	virtual void RestoreState_Implementation(const FBSActorState& State) override;

protected:
	virtual void BeginPlay() override;
	virtual FName ResolvePromptKey(const APawn* InstigatorPawn) const override;

private:
	void ApplyCircuit() const;
	void ApplyLever();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> MeshComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> LeverComponent;
	bool bOn = true;
};

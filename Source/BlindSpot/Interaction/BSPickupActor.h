#pragma once

#include "CoreMinimal.h"
#include "Interaction/BSInteractableActor.h"
#include "BSPickupActor.generated.h"

class UBoxComponent;
class UStaticMeshComponent;

/** Small mesh with a slightly larger query box: common base of things picked up, read or examined. */
UCLASS(Abstract)
class BLINDSPOT_API ABSItemActorBase : public ABSInteractableActor
{
	GENERATED_BODY()

public:
	ABSItemActorBase();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> Mesh;
	/** Story flag set on first use. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName SetFlag;

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void SetFocused_Implementation(bool bFocused) override;
	virtual bool GetHandTarget_Implementation(FTransform& OutTransform) const override;
	virtual void CaptureState_Implementation(FBSActorState& OutState) const override;
	virtual void RestoreState_Implementation(const FBSActorState& State) override;

protected:
	virtual void OnUsedRestored() {}

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> MeshComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UBoxComponent> QueryBox;
	bool bUsed = false;
};

UCLASS()
class BLINDSPOT_API ABSPickupActor : public ABSItemActorBase
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName ItemId;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot", meta = (ClampMin = "1")) int32 Count = 1;

	virtual bool CanInteract_Implementation(APawn* InstigatorPawn) const override;
	virtual void BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit) override;
	/** Something already taken does not come back when its variant is switched on. */
	virtual void SetActorHiddenInGame(bool bNewHidden) override;

protected:
	virtual FName ResolvePromptKey(const APawn* InstigatorPawn) const override;
	virtual void OnUsedRestored() override;

private:
	void HidePickup();
};

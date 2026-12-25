#pragma once

#include "CoreMinimal.h"
#include "Interaction/BSPickupActor.h"
#include "BSInspectableActor.generated.h"

/** Object turned over in the inspection view; stays in the world. */
UCLASS()
class BLINDSPOT_API ABSInspectableActor : public ABSItemActorBase
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName ItemId;

	virtual bool CanInteract_Implementation(APawn* InstigatorPawn) const override;
	virtual void BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit) override;

protected:
	virtual FName ResolvePromptKey(const APawn* InstigatorPawn) const override;
	virtual void OnRaised() override;
};

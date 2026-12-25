#pragma once

#include "CoreMinimal.h"
#include "Interaction/BSPickupActor.h"
#include "BSReadableActor.generated.h"

/** Page, file or note opened in the document reader; stays in the world. */
UCLASS()
class BLINDSPOT_API ABSReadableActor : public ABSItemActorBase
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName DocumentId;

	virtual bool CanInteract_Implementation(APawn* InstigatorPawn) const override;
	virtual void BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit) override;

protected:
	virtual FName ResolvePromptKey(const APawn* InstigatorPawn) const override;
	virtual void OnRaised() override;
};

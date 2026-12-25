#pragma once

#include "CoreMinimal.h"
#include "Interaction/BSSaveableActor.h"
#include "BSInteractableActor.generated.h"

class UBSInventoryComponent;

/** Saveable actor the player can use. Defaults: always usable, single press, no hand target. */
UCLASS(Abstract)
class BLINDSPOT_API ABSInteractableActor : public ABSSaveableActor, public IInteractable
{
	GENERATED_BODY()

public:
	virtual bool CanInteract_Implementation(APawn* InstigatorPawn) const override;
	virtual FText GetInteractionText_Implementation(APawn* InstigatorPawn) const override;
	virtual EBSInteractionType GetInteractionType_Implementation() const override;
	virtual float GetHoldDuration_Implementation() const override;

	/** Overrides the class's own prompt key. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot|Interaction")
	FName PromptKey;

protected:
	/** Localization key of the current prompt. */
	virtual FName ResolvePromptKey(const APawn* InstigatorPawn) const;
	static UBSInventoryComponent* InventoryOf(const APawn* Pawn);
};

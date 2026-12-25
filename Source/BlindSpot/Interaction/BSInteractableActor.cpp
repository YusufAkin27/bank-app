#include "Interaction/BSInteractableActor.h"

#include "GameFramework/Pawn.h"
#include "Inventory/BSInventoryComponent.h"
#include "Player/BSPlayerCharacter.h"
#include "UI/BSLocalization.h"

bool ABSInteractableActor::CanInteract_Implementation(APawn* InstigatorPawn) const
{
	return InstigatorPawn != nullptr;
}

FText ABSInteractableActor::GetInteractionText_Implementation(APawn* InstigatorPawn) const
{
	const FName Key = PromptKey.IsNone() ? ResolvePromptKey(InstigatorPawn) : PromptKey;
	return Key.IsNone() ? FText::GetEmpty() : BSLoc::Text(Key);
}

EBSInteractionType ABSInteractableActor::GetInteractionType_Implementation() const
{
	return EBSInteractionType::Press;
}

float ABSInteractableActor::GetHoldDuration_Implementation() const
{
	return 0.f;
}

FName ABSInteractableActor::ResolvePromptKey(const APawn* InstigatorPawn) const
{
	return TEXT("Prompt_Use");
}

UBSInventoryComponent* ABSInteractableActor::InventoryOf(const APawn* Pawn)
{
	const ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(Pawn);
	return Player ? Player->GetInventory() : nullptr;
}

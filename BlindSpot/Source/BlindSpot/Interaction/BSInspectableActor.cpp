#include "Interaction/BSInspectableActor.h"

#include "Interaction/BSWorldHelpers.h"
#include "UI/BSUISubsystem.h"

bool ABSInspectableActor::CanInteract_Implementation(APawn* InstigatorPawn) const
{
	return !ItemId.IsNone() && Super::CanInteract_Implementation(InstigatorPawn);
}

FName ABSInspectableActor::ResolvePromptKey(const APawn* InstigatorPawn) const
{
	return TEXT("Prompt_Inspect");
}

void ABSInspectableActor::BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit)
{
	BSWorld::PlayCueAt(this, TEXT("Cloth"), GetActorLocation(), 0.6f);
	RaiseToEyes(InstigatorPawn, EBSPlayerAnim::PhotoInspect);
}

void ABSInspectableActor::OnRaised()
{
	if (UBSUISubsystem* UI = BSWorld::GameSubsystem<UBSUISubsystem>(this)) { UI->OpenInspect(ItemId); }
	bUsed = true;
	BSWorld::SetStoryFlag(this, SetFlag);
}

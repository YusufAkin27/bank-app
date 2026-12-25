#include "Interaction/BSReadableActor.h"

#include "Interaction/BSWorldHelpers.h"
#include "Story/BSObjectiveSubsystem.h"
#include "UI/BSUISubsystem.h"

bool ABSReadableActor::CanInteract_Implementation(APawn* InstigatorPawn) const
{
	return !DocumentId.IsNone() && Super::CanInteract_Implementation(InstigatorPawn);
}

FName ABSReadableActor::ResolvePromptKey(const APawn* InstigatorPawn) const
{
	return TEXT("Prompt_Read");
}

void ABSReadableActor::BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit)
{
	BSWorld::PlayCueAt(this, TEXT("Paper"), GetActorLocation());
	RaiseToEyes(InstigatorPawn, EBSPlayerAnim::DocumentRead);
}

void ABSReadableActor::OnRaised()
{
	if (UBSUISubsystem* UI = BSWorld::GameSubsystem<UBSUISubsystem>(this)) { UI->OpenDocument(DocumentId); }
	if (UBSObjectiveSubsystem* Story = BSWorld::GameSubsystem<UBSObjectiveSubsystem>(this)) { Story->MarkDocumentRead(DocumentId); }
	bUsed = true;
	BSWorld::SetStoryFlag(this, SetFlag);
}

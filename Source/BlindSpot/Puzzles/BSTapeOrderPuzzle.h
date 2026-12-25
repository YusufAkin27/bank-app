#pragma once

#include "CoreMinimal.h"
#include "Puzzles/BSArrangementPuzzle.h"
#include "BSTapeOrderPuzzle.generated.h"

/** Row of tape recorders whose reels must hang in the order they were recorded, not in the order they are numbered. */
UCLASS()
class BLINDSPOT_API ABSTapeOrderPuzzle : public ABSArrangementPuzzle
{
	GENERATED_BODY()

public:
	ABSTapeOrderPuzzle();

protected:
	virtual void OnPartUsed(const FBSPuzzlePart& Part, APawn* InstigatorPawn) override;
};

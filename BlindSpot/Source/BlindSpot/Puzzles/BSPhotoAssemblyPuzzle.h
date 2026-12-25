#pragma once

#include "CoreMinimal.h"
#include "Puzzles/BSArrangementPuzzle.h"
#include "BSPhotoAssemblyPuzzle.generated.h"

/** Torn photograph, pinned to a board: pieces are swapped and turned. Pressing the raised piece turns it. */
UCLASS()
class BLINDSPOT_API ABSPhotoAssemblyPuzzle : public ABSArrangementPuzzle
{
	GENERATED_BODY()

public:
	ABSPhotoAssemblyPuzzle();

protected:
	virtual void OnPartUsed(const FBSPuzzlePart& Part, APawn* InstigatorPawn) override;
	virtual int32 GetTurns() const override { return 4; }
};

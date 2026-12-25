#pragma once

#include "Core/Logic/PuzzleModels.h"
#include "CoreMinimal.h"
#include "Puzzles/BSPuzzleBase.h"
#include "BSArrangementPuzzle.generated.h"

/** Pieces on places, piece I belongs on place I. Shared by the tape reels and the torn photograph. Optional sockets Place_0.. */
UCLASS(Abstract)
class BLINDSPOT_API ABSArrangementPuzzle : public ABSPuzzleBase
{
	GENERATED_BODY()

public:
	/** One per piece, in the right order. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TArray<TSoftObjectPtr<UStaticMesh>> PieceMeshes;
	/** Localised label per piece, shown in the prompt; may be empty. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TArray<FName> PieceKeys;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle", meta = (ClampMin = "2")) int32 PieceCount = 5;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle", meta = (ClampMin = "1")) int32 Columns = 5;
	/** Horizontal and vertical distance of the places. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FVector2D Spacing = FVector2D(30.0, 30.0);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FVector FirstPlaceOffset = FVector(0.0, 10.0, 0.0);
	/** Changes the starting order only. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") int32 Seed = 7;

protected:
	virtual void BuildPuzzle() override;
	virtual void RefreshVisuals() override;
	virtual FText GetPartText(const FBSPuzzlePart& Part, const APawn* InstigatorPawn) const override;
	virtual FString SaveModel() const override;
	virtual void LoadModel(const FString& Text) override;
	virtual void OnPuzzleSolved(bool bRestored) override;

	virtual int32 GetTurns() const { return 1; }
	/** Solves when everything is in place, counts useless moves otherwise. */
	void CheckResult(int32 CorrectBefore);

	BSLogic::ArrangementModel Model;

private:
	FVector PlaceOffset(int32 Place) const;
	/** Moves since something last got better. */
	int32 Wandering = 0;
};

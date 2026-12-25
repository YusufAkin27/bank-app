#pragma once

#include "Core/Logic/PuzzleModels.h"
#include "CoreMinimal.h"
#include "Puzzles/BSPuzzleBase.h"
#include "BSSymbolMatchPuzzle.generated.h"

/** Drums with painted symbols, turned until they repeat the row hidden in the playroom mural. Optional sockets Ring_0.. */
UCLASS()
class BLINDSPOT_API ABSSymbolMatchPuzzle : public ABSPuzzleBase
{
	GENERATED_BODY()

public:
	ABSSymbolMatchPuzzle();

	/** Symbol per drum: index into SymbolKeys. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TArray<int32> Target = { 0, 2, 1, 5 };
	/** Name of each symbol; their number is the number of faces. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TArray<FName> SymbolKeys;
	/** Drum with its axis along X and symbol 0 to the front. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TSoftObjectPtr<UStaticMesh> RingMesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle", meta = (Units = "cm")) float RingSpacing = 9.f;

protected:
	virtual void BuildPuzzle() override;
	virtual void RefreshVisuals() override;
	virtual void OnPartUsed(const FBSPuzzlePart& Part, APawn* InstigatorPawn) override;
	virtual FText GetPartText(const FBSPuzzlePart& Part, const APawn* InstigatorPawn) const override;
	virtual FString SaveModel() const override;
	virtual void LoadModel(const FString& Text) override;
	virtual void OnPuzzleSolved(bool bRestored) override;

private:
	BSLogic::SymbolMatchModel Model;
	int32 Moves = 0;
};

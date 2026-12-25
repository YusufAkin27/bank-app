#pragma once

#include "Core/Logic/PuzzleModels.h"
#include "CoreMinimal.h"
#include "Puzzles/BSPuzzleBase.h"
#include "BSCircuitPuzzle.generated.h"

/** Junction box: turn the tiles until current runs from the source to the sink. Optional sockets Tile_0.. */
UCLASS()
class BLINDSPOT_API ABSCircuitPuzzle : public ABSPuzzleBase
{
	GENERATED_BODY()

public:
	ABSCircuitPuzzle();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle", meta = (ClampMin = "1")) int32 Width = 4;
	/** Wire directions of each tile in the solution: up 1, right 2, down 4, left 8; 0 = no tile. Row by row from the top left. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TArray<int32> Tiles = { 2, 10, 12, 0, 0, 0, 5, 0, 0, 0, 3, 8 };
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") int32 Source = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") int32 Sink = 11;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") int32 Seed = 3;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle", meta = (Units = "cm")) float TileSize = 8.f;
	/** Circuit that gets power; may be empty. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FName Circuit;
	/** Wire up, seen from the front. Custom primitive data 0 is 1 on every live tile. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TSoftObjectPtr<UStaticMesh> EndMesh;
	/** Up and down. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TSoftObjectPtr<UStaticMesh> StraightMesh;
	/** Up and right. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TSoftObjectPtr<UStaticMesh> CornerMesh;
	/** Up, right and down. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TSoftObjectPtr<UStaticMesh> TeeMesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TSoftObjectPtr<UStaticMesh> CrossMesh;

protected:
	virtual void BuildPuzzle() override;
	virtual void RefreshVisuals() override;
	virtual void OnPartUsed(const FBSPuzzlePart& Part, APawn* InstigatorPawn) override;
	virtual FString SaveModel() const override;
	virtual void LoadModel(const FString& Text) override;
	virtual void OnPuzzleSolved(bool bRestored) override;

private:
	const TSoftObjectPtr<UStaticMesh>& MeshFor(BSLogic::WireShape Shape) const;

	BSLogic::CircuitModel Model;
	int32 Moves = 0;
};

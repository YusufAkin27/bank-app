#pragma once

#include "Core/Logic/PuzzleModels.h"
#include "CoreMinimal.h"
#include "Puzzles/BSPuzzleBase.h"
#include "BSValvePuzzle.generated.h"

class ABSWaterVolume;

/**
 * Handwheels of a flooded room, turned with circular or back-and-forth mouse movement. The right wheel lowers the
 * water while it turns; a wrong one binds and is pushed shut again. Optional sockets Valve_0..
 */
UCLASS()
class BLINDSPOT_API ABSValvePuzzle : public ABSPuzzleBase
{
	GENERATED_BODY()

public:
	ABSValvePuzzle();

	virtual void Tick(float DeltaSeconds) override;

	/** Valve opened at step 1, 2, 3.. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TArray<int32> Order = { 1, 0, 2 };
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle", meta = (ClampMin = "0.25")) float TurnsToOpen = 3.f;
	/** Name plate per valve, shown in the prompt. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TArray<FName> ValveKeys;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TSoftObjectPtr<UStaticMesh> WheelMesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle", meta = (Units = "cm")) float ValveSpacing = 55.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle", meta = (Units = "cm")) float WheelRadius = 16.f;
	/** Look input for one revolution. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") float LookPerTurn = 110.f;
	/** The nearest volume within 30 m when empty. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Puzzle") TObjectPtr<ABSWaterVolume> Water;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle", meta = (Units = "cm", ClampMin = "1")) float DrainedDepthCm = 3.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") float DrainCmPerSecond = 5.f;

protected:
	virtual void BuildPuzzle() override;
	virtual void RefreshVisuals() override;
	virtual void OnPartUsed(const FBSPuzzlePart& Part, APawn* InstigatorPawn) override;
	virtual void OnPartDragged(const FBSPuzzlePart& Part, FVector2D LookDelta, float DeltaTime) override;
	virtual void OnPartReleased(const FBSPuzzlePart& Part) override;
	virtual FText GetPartText(const FBSPuzzlePart& Part, const APawn* InstigatorPawn) const override;
	virtual FString SaveModel() const override;
	virtual void LoadModel(const FString& Text) override;
	virtual void OnPuzzleSolved(bool bRestored) override;

private:
	float WantedDepth() const;
	void SetWaterDepth(float DepthCm);

	BSLogic::ValveModel Model;
	float FloodedDepthCm = 0.f;
	int32 HeldValve = INDEX_NONE;
	bool bBindReported = false;
	/** Revolutions until the next creak. */
	float CreakIn = 0.f;
};

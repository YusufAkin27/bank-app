#pragma once

#include "Core/Logic/PuzzleModels.h"
#include "CoreMinimal.h"
#include "Puzzles/BSPuzzleBase.h"
#include "BSFusePanelPuzzle.generated.h"

class UBSInventoryComponent;

/**
 * Fuse cabinet of one circuit. Dead circuit: press a slot to swap carried fuses in and out, then hold the main lever.
 * A wrong rating trips the lever and comes back whole. While the circuit has power the cabinet is not usable.
 * Optional sockets on the body: Fuse_0.., Main_0.
 */
UCLASS()
class BLINDSPOT_API ABSFusePanelPuzzle : public ABSPuzzleBase
{
	GENERATED_BODY()

public:
	ABSFusePanelPuzzle();

	/** Circuit that gets power when the lever stays up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FName Circuit;
	/** Item per slot, left to right. The number in the id is the rating (Fuse10A). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TArray<FName> RequiredFuses;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TSoftObjectPtr<UStaticMesh> LeverMesh;
	/** Roll of the lever, down and up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle", meta = (Units = "deg")) float LeverOffRoll = 40.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle", meta = (Units = "deg")) float LeverOnRoll = -40.f;

	virtual bool CanInteract_Implementation(APawn* InstigatorPawn) const override;

protected:
	virtual void BeginPlay() override;
	virtual void BuildPuzzle() override;
	virtual void RefreshVisuals() override;
	virtual void OnPartUsed(const FBSPuzzlePart& Part, APawn* InstigatorPawn) override;
	virtual FText GetPartText(const FBSPuzzlePart& Part, const APawn* InstigatorPawn) const override;
	virtual bool IsUsableWhenSolved() const override { return true; }
	virtual FString SaveModel() const override;
	virtual void LoadModel(const FString& Text) override;
	virtual void OnPuzzleSolved(bool bRestored) override;

private:
	UFUNCTION() void HandleCircuitChanged(FName ChangedCircuit, bool bPowered);
	bool HasSupply() const;
	void PowerCircuit() const;
	void UseSlot(int32 Slot, UBSInventoryComponent& Inventory);
	void ThrowLever();
	/** Makes the puzzle solvable whatever happened to the fuses in the map. */
	bool TryTakeSpare(int32 Rating, UBSInventoryComponent& Inventory);
	static std::vector<int> HeldRatings(const UBSInventoryComponent& Inventory);
	static int32 RatingOf(FName ItemId);
	static FName ItemOf(int32 Rating);

	BSLogic::FusePanelModel Model;
};

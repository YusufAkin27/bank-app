#pragma once

#include "Core/Logic/PuzzleModels.h"
#include "CoreMinimal.h"
#include "Puzzles/BSPuzzleBase.h"
#include "BSWordEntryPuzzle.generated.h"

/**
 * One letter wheel per character, moved with four keys and confirmed with a fifth. Works with a gamepad and never
 * depends on the keyboard layout. Optional sockets Left_0, Right_0, Up_0, Down_0, Enter_0.
 */
UCLASS(Abstract)
class BLINDSPOT_API ABSWordEntryPuzzle : public ABSPuzzleBase
{
	GENERATED_BODY()

public:
	/** Letters, digits and spaces; case is ignored (Turkish rules). The same in both languages. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FString Answer;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FVector ScreenCentre = FVector(0.0, 12.0, 24.0);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FVector2D ScreenSizeCm = FVector2D(30.0, 22.0);
	/** Middle of the arrow keys. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FVector KeysCentre = FVector(0.0, 24.0, 3.0);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FLinearColor ScreenColor = FLinearColor(0.20f, 0.90f, 0.42f);

protected:
	virtual void BuildPuzzle() override;
	virtual void RefreshVisuals() override;
	virtual void OnPartUsed(const FBSPuzzlePart& Part, APawn* InstigatorPawn) override;
	virtual FString SaveModel() const override;
	virtual void LoadModel(const FString& Text) override;

	/** Line above the wheels. */
	virtual FText GetScreenHeader() const { return FText::GetEmpty(); }
	/** Replaces the wheels after the solution; empty keeps the word. */
	virtual FText GetSolvedText() const { return FText::GetEmpty(); }

	BSLogic::WordEntryModel Model;

private:
	UPROPERTY(Transient) TObjectPtr<UWidgetComponent> Screen;
};

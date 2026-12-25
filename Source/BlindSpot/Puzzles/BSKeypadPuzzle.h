#pragma once

#include "Core/Logic/PuzzleModels.h"
#include "CoreMinimal.h"
#include "Engine/EngineTypes.h"
#include "Puzzles/BSPuzzleBase.h"
#include "BSKeypadPuzzle.generated.h"

class ABSDoorActor;

/** Door lock with ten digits and a clear key. Every third wrong code pauses it for five seconds; it never locks for good. */
UCLASS()
class BLINDSPOT_API ABSKeypadPuzzle : public ABSPuzzleBase
{
	GENERATED_BODY()

public:
	ABSKeypadPuzzle();

	/** Digits only. The default is the time on the stopped clock in the lobby, 10:09. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FString Code = TEXT("1009");
	/** Unlocked by the right code. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Puzzle") TObjectPtr<ABSDoorActor> Door;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle", meta = (Units = "cm")) float KeySpacing = 3.2f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FVector KeysCentre = FVector(0.0, 3.0, -2.0);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FVector ScreenCentre = FVector(0.0, 3.1, 8.0);

protected:
	virtual void BuildPuzzle() override;
	virtual void RefreshVisuals() override;
	virtual void OnPartUsed(const FBSPuzzlePart& Part, APawn* InstigatorPawn) override;
	virtual FText GetPartText(const FBSPuzzlePart& Part, const APawn* InstigatorPawn) const override;
	virtual FString SaveModel() const override;
	virtual void LoadModel(const FString& Text) override;
	virtual void OnPuzzleSolved(bool bRestored) override;

private:
	void EndPause();

	BSLogic::KeypadModel Model;
	UPROPERTY(Transient) TObjectPtr<UWidgetComponent> Screen;
	bool bPaused = false;
	FTimerHandle PauseTimer;
};

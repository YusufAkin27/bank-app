#pragma once

#include "CoreMinimal.h"
#include "Puzzles/BSWordEntryPuzzle.h"
#include "BSComputerPuzzle.generated.h"

/** Archive terminal that asks for a file number and prints the entry behind it. */
UCLASS()
class BLINDSPOT_API ABSComputerPuzzle : public ABSWordEntryPuzzle
{
	GENERATED_BODY()

public:
	ABSComputerPuzzle();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FName PromptKey = TEXT("Puz_ComputerPrompt");
	/** Text on the screen after the right number. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FName ResultKey = TEXT("Puz_ComputerResult");

protected:
	virtual FText GetScreenHeader() const override;
	virtual FText GetSolvedText() const override;
};

#include "Puzzles/BSComputerPuzzle.h"

#include "UI/BSLocalization.h"

ABSComputerPuzzle::ABSComputerPuzzle()
{
	Answer = TEXT("3487"); // Printed on the patient file.
	HintKey = TEXT("Puz_HintComputer");
}

FText ABSComputerPuzzle::GetScreenHeader() const { return BSLoc::Text(PromptKey); }
FText ABSComputerPuzzle::GetSolvedText() const { return BSLoc::Text(ResultKey); }

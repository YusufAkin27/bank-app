#include "Puzzles/BSTapeOrderPuzzle.h"

ABSTapeOrderPuzzle::ABSTapeOrderPuzzle()
{
	PieceKeys = { TEXT("Tape_1"), TEXT("Tape_2"), TEXT("Tape_3"), TEXT("Tape_4"), TEXT("Tape_5") };
	HintKey = TEXT("Puz_HintTapes");
}

void ABSTapeOrderPuzzle::OnPartUsed(const FBSPuzzlePart& Part, APawn*)
{
	const int32 Before = Model.CorrectCount();
	const bool bSwaps = Model.GetSelected() >= 0 && Model.GetSelected() != Part.Index;
	Model.Press(Part.Index);
	PlayCue(TEXT("Pickup"), 0.05f);
	if (bSwaps) { CheckResult(Before); }
	else { RefreshVisuals(); }
}

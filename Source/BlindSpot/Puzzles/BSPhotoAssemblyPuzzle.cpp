#include "Puzzles/BSPhotoAssemblyPuzzle.h"

ABSPhotoAssemblyPuzzle::ABSPhotoAssemblyPuzzle()
{
	PieceCount = 9;
	Columns = 3;
	Spacing = FVector2D(9.0, 9.0); // Square, or a turned piece would not fit.
	FirstPlaceOffset = FVector(0.0, 2.0, 9.0);
	HintKey = TEXT("Puz_HintPhoto");
}

void ABSPhotoAssemblyPuzzle::OnPartUsed(const FBSPuzzlePart& Part, APawn*)
{
	const int32 Before = Model.CorrectCount();
	PlayCue(TEXT("Paper"), 0.05f);
	if (Model.GetSelected() < 0)
	{
		Model.Press(Part.Index);
		RefreshVisuals();
		return;
	}
	if (Model.GetSelected() == Part.Index) { Model.Turn(Part.Index); }
	else { Model.Press(Part.Index); }
	CheckResult(Before);
}

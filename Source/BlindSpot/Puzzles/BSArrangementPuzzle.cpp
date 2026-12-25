#include "Puzzles/BSArrangementPuzzle.h"

#include "Components/StaticMeshComponent.h"
#include "Puzzles/BSPuzzleText.h"
#include "UI/BSLocalization.h"

namespace
{
	const FName ArrangementPlace(TEXT("Place"));
}

FVector ABSArrangementPuzzle::PlaceOffset(int32 Place) const
{
	const int32 Column = Place % FMath::Max(1, Columns);
	const int32 Row = Place / FMath::Max(1, Columns);
	const FVector Fallback = FirstPlaceOffset + FVector((Column - (Columns - 1) * 0.5) * Spacing.X, 0.0, -Row * Spacing.Y);
	return SocketOr(TEXT("Place"), Place, Fallback);
}

void ABSArrangementPuzzle::BuildPuzzle()
{
	Model = BSLogic::ArrangementModel(PieceCount, GetTurns(), static_cast<std::uint32_t>(Seed));
	for (int32 I = 0; I < Model.Num(); ++I)
	{
		// The box marks place I; the visual is piece I and travels between the places.
		AddPart(ArrangementPlace, I, PlaceOffset(I), FVector(Spacing.X * 0.46, 4.0, Spacing.Y * 0.46), PieceMeshes.IsValidIndex(I) ? PieceMeshes[I] : TSoftObjectPtr<UStaticMesh>());
	}
}

void ABSArrangementPuzzle::RefreshVisuals()
{
	for (int32 Place = 0; Place < Model.Num(); ++Place)
	{
		const int32 Piece = Model.PieceAt(Place);
		const FBSPuzzlePart* Part = FindPart(ArrangementPlace, Piece);
		if (!Part || !Part->Visual) { continue; }
		const FVector Lift(0.0, Model.GetSelected() == Place ? 3.0 : 0.0, 0.0);
		const double Angle = UE_DOUBLE_TWO_PI * Model.RotationOf(Piece) / FMath::Max(1, GetTurns());
		Part->Visual->SetRelativeLocationAndRotation(PlaceOffset(Place) + Lift, FQuat(FVector::YAxisVector, Angle));
	}
}

FText ABSArrangementPuzzle::GetPartText(const FBSPuzzlePart& Part, const APawn*) const
{
	const int32 Selected = Model.GetSelected();
	const TCHAR* VerbKey = TEXT("Puz_PieceSwap");
	if (Selected < 0) { VerbKey = TEXT("Puz_PieceTake"); }
	else if (Selected == Part.Index) { VerbKey = GetTurns() > 1 ? TEXT("Puz_PieceTurn") : TEXT("Puz_PieceBack"); }
	const FText Verb = BSLoc::Text(VerbKey);
	const int32 Piece = Model.PieceAt(Part.Index);
	return PieceKeys.IsValidIndex(Piece) ? BSLoc::Format(TEXT("Puz_PieceNamed"), { BSLoc::Text(PieceKeys[Piece]), Verb }) : Verb;
}

void ABSArrangementPuzzle::CheckResult(int32 CorrectBefore)
{
	RefreshVisuals();
	if (Model.IsSolved())
	{
		Solve();
		return;
	}
	Wandering = Model.CorrectCount() > CorrectBefore ? 0 : Wandering + 1;
	if (Wandering >= Model.Num() * 2)
	{
		Wandering = 0;
		ReportFailure();
	}
}

void ABSArrangementPuzzle::OnPuzzleSolved(bool)
{
	// Solved from outside: put every piece in its place.
	if (!Model.IsSolved() && Model.GetSelected() >= 0) { Model.Press(Model.GetSelected()); }
	for (int32 Place = 0; Place < Model.Num() && !Model.IsSolved(); ++Place)
	{
		for (int32 From = Place + 1; From < Model.Num(); ++From)
		{
			if (Model.PieceAt(From) != Place) { continue; }
			Model.Press(From);
			Model.Press(Place);
			break;
		}
		while (Model.RotationOf(Place) != 0) { Model.Turn(Place); }
	}
	RefreshVisuals();
}

FString ABSArrangementPuzzle::SaveModel() const { return BSPuzzle::ToFString(Model.Serialize()); }
void ABSArrangementPuzzle::LoadModel(const FString& Text) { Model.Restore(BSPuzzle::ToStd(Text)); }

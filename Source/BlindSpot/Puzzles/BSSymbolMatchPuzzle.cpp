#include "Puzzles/BSSymbolMatchPuzzle.h"

#include "Components/StaticMeshComponent.h"
#include "Puzzles/BSPuzzleText.h"
#include "UI/BSLocalization.h"

ABSSymbolMatchPuzzle::ABSSymbolMatchPuzzle()
{
	SymbolKeys = { TEXT("Symbol_Mountain"), TEXT("Symbol_Star"), TEXT("Symbol_Mushroom"), TEXT("Symbol_Bird"), TEXT("Symbol_Moon"), TEXT("Symbol_Door") };
	HintKey = TEXT("Puz_HintSymbols");
}

void ABSSymbolMatchPuzzle::BuildPuzzle()
{
	if (Target.IsEmpty()) { Target.Add(1); }
	Model = BSLogic::SymbolMatchModel(BSPuzzle::ToVector(Target), SymbolKeys.Num());
	for (int32 I = 0; I < Model.Num(); ++I)
	{
		const FVector Offset = SocketOr(TEXT("Ring"), I, FVector((I - (Model.Num() - 1) * 0.5) * RingSpacing, 6.0, 0.0));
		AddPart(TEXT("Ring"), I, Offset, FVector(RingSpacing * 0.45, 6.0, 6.0), RingMesh);
	}
}

void ABSSymbolMatchPuzzle::RefreshVisuals()
{
	for (const FBSPuzzlePart& Part : Parts)
	{
		if (Part.Visual) { Part.Visual->SetRelativeRotation(FQuat(FVector::XAxisVector, UE_DOUBLE_TWO_PI * Model.At(Part.Index) / FMath::Max(2, SymbolKeys.Num()))); }
	}
}

FText ABSSymbolMatchPuzzle::GetPartText(const FBSPuzzlePart& Part, const APawn*) const
{
	const int32 Symbol = Model.At(Part.Index);
	return BSLoc::Format(TEXT("Puz_RingTurn"), { SymbolKeys.IsValidIndex(Symbol) ? BSLoc::Text(SymbolKeys[Symbol]) : FText::AsNumber(Symbol + 1) });
}

void ABSSymbolMatchPuzzle::OnPartUsed(const FBSPuzzlePart& Part, APawn*)
{
	Model.Rotate(Part.Index, 1);
	PlayCue(TEXT("Handle_Rattle"), 0.08f);
	RefreshVisuals();
	if (Model.IsSolved()) { Solve(); }
	else if (++Moves % 12 == 0) { ReportFailure(); }
}

void ABSSymbolMatchPuzzle::OnPuzzleSolved(bool bRestored)
{
	for (int32 I = 0; I < Model.Num(); ++I) { while (!Model.IsSolved() && Model.At(I) != Model.TargetAt(I)) { Model.Rotate(I, 1); } }
	RefreshVisuals();
	if (!bRestored) { PlayCue(TEXT("Door_Unlock"), 0.2f); }
}

FString ABSSymbolMatchPuzzle::SaveModel() const { return BSPuzzle::ToFString(Model.Serialize()); }
void ABSSymbolMatchPuzzle::LoadModel(const FString& Text) { Model.Restore(BSPuzzle::ToStd(Text)); }

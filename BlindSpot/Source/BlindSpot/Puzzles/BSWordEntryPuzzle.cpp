#include "Puzzles/BSWordEntryPuzzle.h"

#include "Components/WidgetComponent.h"
#include "Puzzles/BSPuzzleText.h"

void ABSWordEntryPuzzle::BuildPuzzle()
{
	Model = BSLogic::WordEntryModel(BSPuzzle::ToWide(Answer));
	ensureMsgf(Model.Num() > 0, TEXT("%s: Answer has no usable character"), *GetName());

	const FVector Key(2.2, 2.0, 2.2);
	AddPart(TEXT("Left"), 0, SocketOr(TEXT("Left"), 0, KeysCentre + FVector(-5.0, 0.0, 0.0)), Key);
	AddPart(TEXT("Down"), 0, SocketOr(TEXT("Down"), 0, KeysCentre), Key);
	AddPart(TEXT("Right"), 0, SocketOr(TEXT("Right"), 0, KeysCentre + FVector(5.0, 0.0, 0.0)), Key);
	AddPart(TEXT("Up"), 0, SocketOr(TEXT("Up"), 0, KeysCentre + FVector(0.0, 0.0, 5.0)), Key);
	AddPart(TEXT("Enter"), 0, SocketOr(TEXT("Enter"), 0, KeysCentre + FVector(11.0, 0.0, 0.0)), Key);
	Screen = AddScreen(ScreenCentre, ScreenSizeCm, FIntPoint(640, FMath::Max(32, FMath::RoundToInt32(640.0 * ScreenSizeCm.Y / FMath::Max(1.0, ScreenSizeCm.X)))));
}

void ABSWordEntryPuzzle::RefreshVisuals()
{
	if (IsSolved() && !GetSolvedText().IsEmpty())
	{
		SetScreenText(Screen, GetSolvedText(), ScreenColor, 24.f);
		return;
	}
	const FString Word = BSPuzzle::FromWide(Model.Word());
	FString Line;
	for (int32 I = 0; I < Word.Len(); ++I)
	{
		const TCHAR C = Word[I] == TEXT(' ') ? TEXT('_') : Word[I];
		const bool bCursor = I == Model.GetCursor();
		Line.AppendChar(bCursor ? TEXT('[') : TEXT(' '));
		Line.AppendChar(C);
		Line.AppendChar(bCursor ? TEXT(']') : TEXT(' '));
	}
	const FText Header = GetScreenHeader();
	SetScreenText(Screen, FText::FromString(Header.IsEmpty() ? Line : Header.ToString() + TEXT("\n\n") + Line), ScreenColor, 30.f);
}

void ABSWordEntryPuzzle::OnPartUsed(const FBSPuzzlePart& Part, APawn*)
{
	PlayCue(TEXT("Ui_Click"));
	if (Part.Id == TEXT("Left")) { Model.MoveCursor(-1); }
	else if (Part.Id == TEXT("Right")) { Model.MoveCursor(1); }
	else if (Part.Id == TEXT("Up")) { Model.Spin(-1); }
	else if (Part.Id == TEXT("Down")) { Model.Spin(1); }
	else if (Model.Submit())
	{
		Solve();
		return;
	}
	else
	{
		PlayCue(TEXT("Door_Locked"), 0.1f);
		ReportFailure();
	}
	RefreshVisuals();
}

FString ABSWordEntryPuzzle::SaveModel() const { return BSPuzzle::ToFString(Model.Serialize()); }
void ABSWordEntryPuzzle::LoadModel(const FString& Text) { Model.Restore(BSPuzzle::ToStd(Text)); }

#include "Puzzles/BSKeypadPuzzle.h"

#include "Components/WidgetComponent.h"
#include "Interaction/BSDoorActor.h"
#include "Puzzles/BSPuzzleText.h"
#include "TimerManager.h"
#include "UI/BSLocalization.h"

namespace
{
	constexpr int32 KeypadClear = 10;
	const FLinearColor KeypadGreen(0.10f, 0.85f, 0.28f);
	const FLinearColor KeypadRed(0.90f, 0.07f, 0.05f);
}

ABSKeypadPuzzle::ABSKeypadPuzzle() { HintKey = TEXT("Puz_HintKeypad"); }

void ABSKeypadPuzzle::BuildPuzzle()
{
	// A code with other characters could never be typed.
	FString Digits;
	for (const TCHAR C : Code) { if (C >= TEXT('0') && C <= TEXT('9')) { Digits.AppendChar(C); } }
	Model = BSLogic::KeypadModel(BSPuzzle::ToStd(Digits.IsEmpty() ? FString(TEXT("1009")) : Digits));

	// 1 2 3 / 4 5 6 / 7 8 9 / clear 0
	for (int32 Cell = 0; Cell < 11; ++Cell)
	{
		const int32 Key = Cell < 9 ? Cell + 1 : Cell == 9 ? KeypadClear : 0;
		const FVector Offset = KeysCentre + FVector((Cell % 3 - 1) * KeySpacing, 0.0, (1.5 - Cell / 3) * KeySpacing);
		AddPart(TEXT("Key"), Key, Offset, FVector(KeySpacing * 0.45, 1.2, KeySpacing * 0.45));
	}
	Screen = AddScreen(ScreenCentre, FVector2D(9.0, 2.6), FIntPoint(360, 104));
}

void ABSKeypadPuzzle::RefreshVisuals()
{
	if (IsSolved()) { SetScreenText(Screen, BSLoc::Text(TEXT("Puz_KeypadOpen")), KeypadGreen, 40.f); return; }
	if (bPaused) { SetScreenText(Screen, BSLoc::Text(TEXT("Puz_KeypadWait")), KeypadRed, 40.f); return; }
	FString Shown = BSPuzzle::ToFString(Model.GetEntry());
	while (Shown.Len() < static_cast<int32>(Model.Length())) { Shown.AppendChar(TEXT('-')); }
	SetScreenText(Screen, FText::FromString(Shown), KeypadGreen, 48.f);
}

FText ABSKeypadPuzzle::GetPartText(const FBSPuzzlePart& Part, const APawn*) const
{
	return Part.Index == KeypadClear ? BSLoc::Text(TEXT("Puz_KeyClear")) : FText::AsNumber(Part.Index);
}

void ABSKeypadPuzzle::EndPause()
{
	bPaused = false;
	RefreshVisuals();
}

void ABSKeypadPuzzle::OnPartUsed(const FBSPuzzlePart& Part, APawn*)
{
	if (bPaused) { return; }
	PlayCue(TEXT("Ui_Click"));
	if (Part.Index == KeypadClear) { Model.Clear(); }
	else
	{
		using EResult = BSLogic::KeypadModel::Result;
		const EResult Result = Model.Press(static_cast<char>('0' + Part.Index));
		if (Result == EResult::Accepted)
		{
			Solve();
			return;
		}
		if (Result == EResult::Rejected)
		{
			PlayCue(TEXT("Door_Locked"), 0.3f);
			if (const float Pause = Model.LockSeconds(); Pause > 0.f)
			{
				bPaused = true;
				GetWorldTimerManager().SetTimer(PauseTimer, this, &ABSKeypadPuzzle::EndPause, Pause, false);
			}
			ReportFailure();
		}
	}
	RefreshVisuals();
}

void ABSKeypadPuzzle::OnPuzzleSolved(bool bRestored)
{
	if (bRestored) { return; } // The door saves its own lock.
	PlayCue(TEXT("Door_Unlock"), 0.2f);
	if (Door) { Door->SetLocked(false); }
}

FString ABSKeypadPuzzle::SaveModel() const { return BSPuzzle::ToFString(Model.Serialize()); }
void ABSKeypadPuzzle::LoadModel(const FString& Text) { Model.Restore(BSPuzzle::ToStd(Text)); }

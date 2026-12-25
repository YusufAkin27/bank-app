#include "Puzzles/BSMirrorTextPuzzle.h"

#include "Components/WidgetComponent.h"
#include "Puzzles/BSPuzzleText.h"

ABSMirrorTextPuzzle::ABSMirrorTextPuzzle()
{
	Answer = TEXT("EL\u0130F");
	ScreenCentre = FVector(0.0, 6.0, 8.0);
	ScreenSizeCm = FVector2D(18.0, 5.0);
	KeysCentre = FVector(-3.0, 6.0, -2.0);
	ScreenColor = FLinearColor(0.75f, 0.70f, 0.58f);
	HintKey = TEXT("Puz_HintMirror");
}

void ABSMirrorTextPuzzle::BuildPuzzle()
{
	Super::BuildPuzzle();
	UWidgetComponent* Writing = AddScreen(FVector::ZeroVector, WritingSizeCm, FIntPoint(720, 208), true);
	const FTransform Local = FTransform(Writing->GetRelativeRotation()) * WritingTransform;
	Writing->SetRelativeLocationAndRotation(Local.GetLocation(), Local.GetRotation());
	SetScreenText(Writing, FText::FromString(BSPuzzle::FromWide(Model.GetAnswer())), WritingColor, 110.f, true);
}

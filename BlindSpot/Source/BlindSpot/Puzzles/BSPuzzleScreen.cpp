#include "Puzzles/BSPuzzleScreen.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/TextBlock.h"
#include "UI/BSUIStyle.h"

TSharedRef<SWidget> UBSPuzzleScreen::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		Back = BSUI::Fill(WidgetTree, FLinearColor(0.004f, 0.006f, 0.005f));
		Back->SetHorizontalAlignment(HAlign_Center);
		Back->SetVerticalAlignment(VAlign_Center);
		WidgetTree->RootWidget = Back;
		Block = BSUI::Text(WidgetTree, Text, EBSFont::Typewriter, FontSize, Color, 60);
		Back->SetContent(Block);
		Refresh();
	}
	return Super::RebuildWidget();
}

void UBSPuzzleScreen::SetContent(const FText& InText, const FLinearColor& InColor, float InFontSize, bool bInMirrored)
{
	Text = InText;
	Color = InColor;
	FontSize = InFontSize;
	bMirrored = bInMirrored;
	Refresh();
}

void UBSPuzzleScreen::SetTransparent(bool bInTransparent)
{
	bTransparent = bInTransparent;
	Refresh();
}

void UBSPuzzleScreen::Refresh()
{
	if (!Block || !Back) { return; }
	Back->SetBrushColor(FLinearColor(0.004f, 0.006f, 0.005f, bTransparent ? 0.f : 1.f));
	Block->SetText(Text);
	Block->SetFont(BSUI::Font(EBSFont::Typewriter, FontSize, 60));
	Block->SetColorAndOpacity(FSlateColor(Color));
	Block->SetRenderScale(FVector2D(bMirrored ? -1.0 : 1.0, 1.0)); // A real mirror turns it back.
}

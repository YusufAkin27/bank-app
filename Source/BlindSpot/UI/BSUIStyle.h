// Colours, fonts, generated textures and small widget builders shared by every screen.
#pragma once

#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"
#include "Layout/Margin.h"
#include "Styling/SlateBrush.h"
#include "Types/SlateEnums.h"

class UBorder;
class UCanvasPanel;
class UCanvasPanelSlot;
class UImage;
class UPanelWidget;
class UTextBlock;
class UTexture2D;
class UWidget;
class UWidgetTree;

enum class EBSFont : uint8 { Light, Regular, Typewriter, Handwriting };

namespace BSUI
{
	// Palette: dirty cream of the walls, muted emergency red, lamp amber, khaki of the messenger bag.
	inline const FLinearColor Cream(0.80f, 0.76f, 0.66f, 1.f);
	inline const FLinearColor Dim(0.80f, 0.76f, 0.66f, 0.48f);
	inline const FLinearColor Faint(0.80f, 0.76f, 0.66f, 0.18f);
	inline const FLinearColor Red(0.42f, 0.045f, 0.035f, 1.f);
	inline const FLinearColor Amber(0.86f, 0.52f, 0.20f, 1.f);
	inline const FLinearColor Khaki(0.30f, 0.27f, 0.17f, 1.f);
	inline const FLinearColor Ink(0.035f, 0.032f, 0.030f, 1.f);
	inline const FLinearColor Night(0.006f, 0.007f, 0.008f, 1.f);

	/** Loads the optional fonts of /Game/BlindSpot/UI/Fonts; the caller keeps the result referenced. */
	TArray<UObject*> LoadFonts();
	/** Drops cached textures and fonts; must run before the object system shuts down. */
	void Release();
	/** Project font when present, else the engine's Roboto / Droid Sans Mono. All cover Turkish. */
	FSlateFontInfo Font(EBSFont Face, float Size, int32 LetterSpacing = 0);

	UTexture2D* MakeTexture(int32 Width, int32 Height, const TArray<FColor>& Pixels);
	/** White; alpha grows towards the edges. */
	UTexture2D* VignetteTexture();
	/** White; opaque at the left, clear at the right. */
	UTexture2D* SideShadeTexture();
	/** Aged sheet: fibres, stains, darkened edges, fold. Uses T_UI_Paper when the project has one. */
	UTexture2D* PaperTexture();

	/** Woven canvas of the messenger bag, tileable. */
	UTexture2D* CanvasTexture();

	UTextBlock* Text(UWidgetTree* Tree, const FText& Content, EBSFont Face, float Size, const FLinearColor& Color, int32 LetterSpacing = 0);
	/** Drop shadow, for text over the bright window wall of the corridor. */
	void AddShadow(UTextBlock* Block, float Strength = 0.85f);
	UImage* Texture(UWidgetTree* Tree, UTexture2D* Source, const FLinearColor& Tint);
	UBorder* Fill(UWidgetTree* Tree, const FLinearColor& Color);

	UCanvasPanelSlot* Place(UCanvasPanel* Canvas, UWidget* Child, const FVector2D& Anchor, const FVector2D& Pivot, const FVector2D& Position, const FVector2D& Size = FVector2D::ZeroVector);
	UCanvasPanelSlot* Stretch(UCanvasPanel* Canvas, UWidget* Child, const FMargin& Offsets = FMargin(0.f));

	/** "3:07" or "1:12:07". */
	FText Duration(float Seconds);
}

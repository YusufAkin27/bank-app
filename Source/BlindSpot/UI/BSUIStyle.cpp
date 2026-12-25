#include "UI/BSUIStyle.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Image.h"
#include "Components/TextBlock.h"
#include "Engine/Font.h"
#include "Engine/FontFace.h"
#include "Engine/Texture2D.h"
#include "Fonts/CompositeFont.h"
#include "Misc/PackageName.h"
#include "Styling/CoreStyle.h"
#include "UObject/StrongObjectPtr.h"
#include "UObject/WeakObjectPtr.h"

namespace
{
	struct FFontSlot
	{
		const TCHAR* Path;
		const TCHAR* Fallback;
		TWeakObjectPtr<UObject> Asset;
		TSharedPtr<const FCompositeFont> Composite;
	};

	FFontSlot GFonts[] = {
		{ TEXT("/Game/BlindSpot/UI/Fonts/F_BlindSpot_Light"), TEXT("Light"), nullptr, nullptr },
		{ TEXT("/Game/BlindSpot/UI/Fonts/F_BlindSpot_Regular"), TEXT("Regular"), nullptr, nullptr },
		{ TEXT("/Game/BlindSpot/UI/Fonts/F_BlindSpot_Typewriter"), TEXT("Mono"), nullptr, nullptr },
		{ TEXT("/Game/BlindSpot/UI/Fonts/F_BlindSpot_Handwriting"), TEXT("Italic"), nullptr, nullptr },
	};

	TStrongObjectPtr<UTexture2D> GVignette;
	TStrongObjectPtr<UTexture2D> GSideShade;
	TStrongObjectPtr<UTexture2D> GPaper;
	TStrongObjectPtr<UTexture2D> GCanvas;

	UObject* LoadOptional(const TCHAR* Package)
	{
		// Optional by design: checking first avoids a load warning for every missing asset.
		if (!FPackageName::DoesPackageExist(Package)) { return nullptr; }
		const FString Path = FString(Package) + TEXT(".") + FPackageName::GetShortName(Package);
		return StaticLoadObject(UObject::StaticClass(), nullptr, *Path);
	}

	float Hash(int32 X, int32 Y)
	{
		uint32 H = static_cast<uint32>(X) * 374761393u + static_cast<uint32>(Y) * 668265263u;
		H = (H ^ (H >> 13)) * 1274126177u;
		return static_cast<float>((H ^ (H >> 16)) & 0xFFFFu) / 65535.f;
	}

	float ValueNoise(float X, float Y)
	{
		const int32 IX = FMath::FloorToInt32(X), IY = FMath::FloorToInt32(Y);
		const float FX = FMath::SmoothStep(0.f, 1.f, X - static_cast<float>(IX));
		const float FY = FMath::SmoothStep(0.f, 1.f, Y - static_cast<float>(IY));
		return FMath::Lerp(FMath::Lerp(Hash(IX, IY), Hash(IX + 1, IY), FX), FMath::Lerp(Hash(IX, IY + 1), Hash(IX + 1, IY + 1), FX), FY);
	}

	template <typename TPixel>
	UTexture2D* Generate(int32 Width, int32 Height, TPixel&& Pixel)
	{
		TArray<FColor> Pixels;
		Pixels.SetNumUninitialized(Width * Height);
		for (int32 Y = 0; Y < Height; ++Y) { for (int32 X = 0; X < Width; ++X) { Pixels[Y * Width + X] = Pixel(X, Y); } }
		return BSUI::MakeTexture(Width, Height, Pixels);
	}

	FColor WhiteWithAlpha(float Alpha) { return FColor(255, 255, 255, static_cast<uint8>(FMath::Clamp(Alpha, 0.f, 1.f) * 255.f)); }
}

TArray<UObject*> BSUI::LoadFonts()
{
	TArray<UObject*> Out;
	for (FFontSlot& Slot : GFonts)
	{
		Slot.Composite.Reset();
		UObject* Asset = LoadOptional(Slot.Path);
		Slot.Asset = Asset;
		if (const UFontFace* Face = Cast<UFontFace>(Asset))
		{
			const TSharedRef<FStandaloneCompositeFont> Composite = MakeShared<FStandaloneCompositeFont>();
			FTypefaceEntry& Entry = Composite->DefaultTypeface.Fonts.AddDefaulted_GetRef();
			Entry.Name = TEXT("Regular");
			Entry.Font = FFontData(Face);
			Slot.Composite = Composite;
		}
		if (Asset) { Out.Add(Asset); }
	}
	return Out;
}

void BSUI::Release()
{
	GVignette.Reset();
	GSideShade.Reset();
	GPaper.Reset();
	GCanvas.Reset();
	for (FFontSlot& Slot : GFonts) { Slot.Composite.Reset(); }
}

FSlateFontInfo BSUI::Font(EBSFont Face, float Size, int32 LetterSpacing)
{
	const FFontSlot& Slot = GFonts[static_cast<int32>(Face)];
	FSlateFontInfo Info;
	if (Slot.Composite.IsValid() && Slot.Asset.IsValid()) { Info = FSlateFontInfo(Slot.Composite, Size, TEXT("Regular")); }
	else if (const UFont* Font = Cast<UFont>(Slot.Asset.Get())) { Info = FSlateFontInfo(Font, Size); }
	else { Info = FCoreStyle::GetDefaultFontStyle(Slot.Fallback, Size); }
	Info.LetterSpacing = LetterSpacing;
	return Info;
}

UTexture2D* BSUI::MakeTexture(int32 Width, int32 Height, const TArray<FColor>& Pixels)
{
	check(Pixels.Num() == Width * Height);
	UTexture2D* Texture = UTexture2D::CreateTransient(Width, Height, PF_B8G8R8A8);
	if (!Texture) { return nullptr; }
	Texture->SRGB = true;
	Texture->LODGroup = TEXTUREGROUP_UI;
	FTexture2DMipMap& Mip = Texture->GetPlatformData()->Mips[0];
	FMemory::Memcpy(Mip.BulkData.Lock(LOCK_READ_WRITE), Pixels.GetData(), Pixels.Num() * sizeof(FColor));
	Mip.BulkData.Unlock();
	Texture->UpdateResource();
	return Texture;
}

UTexture2D* BSUI::VignetteTexture()
{
	if (!GVignette.IsValid())
	{
		constexpr int32 Size = 256;
		GVignette.Reset(Generate(Size, Size, [](int32 X, int32 Y)
		{
			const FVector2D P(X / 127.5 - 1.0, Y / 127.5 - 1.0);
			const float Edge = FMath::SmoothStep(0.45f, 1.35f, static_cast<float>(P.Size()));
			return WhiteWithAlpha(Edge + (Hash(X, Y) - 0.5f) / 128.f); // Dither against banding in the dark.
		}));
	}
	return GVignette.Get();
}

UTexture2D* BSUI::SideShadeTexture()
{
	if (!GSideShade.IsValid())
	{
		GSideShade.Reset(Generate(256, 64, [](int32 X, int32 Y)
		{
			return WhiteWithAlpha(1.f - FMath::SmoothStep(0.f, 1.f, X / 255.f) + (Hash(X, Y) - 0.5f) / 100.f);
		}));
	}
	return GSideShade.Get();
}

UTexture2D* BSUI::PaperTexture()
{
	if (GPaper.IsValid()) { return GPaper.Get(); }
	if (UTexture2D* Authored = Cast<UTexture2D>(LoadOptional(TEXT("/Game/BlindSpot/UI/T_UI_Paper"))))
	{
		GPaper.Reset(Authored);
		return Authored;
	}

	constexpr int32 Width = 620, Height = 876; // A4
	GPaper.Reset(Generate(Width, Height, [](int32 X, int32 Y)
	{
		const float U = static_cast<float>(X), V = static_cast<float>(Y);
		const float Fibre = (ValueNoise(U * 0.9f, V * 0.12f) + ValueNoise(U * 0.11f + 40.f, V * 0.8f) - 1.f) * 0.030f + (Hash(X, Y) - 0.5f) * 0.022f;
		const float Mottle = (ValueNoise(U * 0.010f, V * 0.010f) * 0.6f + ValueNoise(U * 0.035f, V * 0.035f) * 0.4f - 0.5f) * 0.10f;

		// Water mark: a darker rim around a slightly lighter patch at the lower right.
		const float Wet = FVector2D((U - 505.f) / 190.f, (V - 770.f) / 150.f).Size() + (ValueNoise(U * 0.02f, V * 0.02f) - 0.5f) * 0.35f;
		const float Rim = FMath::Exp(-FMath::Square((Wet - 1.f) / 0.035f)) * 0.13f + (Wet < 1.f ? 0.030f : 0.f);

		const float EdgeDistance = FMath::Min(FMath::Min(U, Width - 1 - U), FMath::Min(V, Height - 1 - V)) + (ValueNoise(U * 0.05f, V * 0.05f) - 0.5f) * 26.f;
		const float Edge = FMath::Exp(-FMath::Max(EdgeDistance, 0.f) / 26.f) * 0.22f;
		const float FoldOffset = V - Height * 0.5f + (ValueNoise(U * 0.04f, 3.f) - 0.5f) * 3.f;
		const float Fold = FMath::Exp(-FMath::Abs(FoldOffset) / 1.6f) * 0.13f - FMath::Exp(-FMath::Abs(FoldOffset - 4.f) / 2.5f) * 0.05f;

		const float Shade = 1.f + Fibre + Mottle - Rim - Edge - Fold;
		const float Yellowing = Edge + Rim * 0.8f;
		const auto Channel = [Shade](float Base) { return static_cast<uint8>(FMath::Clamp(Base * Shade, 0.f, 1.f) * 255.f); };
		return FColor(Channel(0.78f), Channel(0.73f - Yellowing * 0.10f), Channel(0.60f - Yellowing * 0.30f), 255);
	}));
	return GPaper.Get();
}

UTexture2D* BSUI::CanvasTexture()
{
	if (!GCanvas.IsValid())
	{
		constexpr int32 Size = 256;
		GCanvas.Reset(Generate(Size, Size, [](int32 X, int32 Y)
		{
			constexpr int32 Thread = 4;
			const bool bOver = ((X / Thread) + (Y / Thread)) % 2 == 0;
			const float Across = static_cast<float>((bOver ? Y : X) % Thread) / (Thread - 1) * 2.f - 1.f;
			const float ThreadTone = Hash(bOver ? Y / Thread : 900 + X / Thread, bOver ? X / 64 : Y / 64) * 0.18f;
			const float Shade = 0.62f + 0.24f * (1.f - Across * Across) + ThreadTone + (Hash(X, Y) - 0.5f) * 0.08f;
			const uint8 Value = static_cast<uint8>(FMath::Clamp(Shade, 0.f, 1.f) * 255.f);
			return FColor(Value, Value, Value, 255);
		}));
		if (GCanvas.IsValid())
		{
			GCanvas->AddressX = TA_Wrap;
			GCanvas->AddressY = TA_Wrap;
			GCanvas->UpdateResource();
		}
	}
	return GCanvas.Get();
}

UTextBlock* BSUI::Text(UWidgetTree* Tree, const FText& Content, EBSFont Face, float Size, const FLinearColor& Color, int32 LetterSpacing)
{
	UTextBlock* Block = Tree->ConstructWidget<UTextBlock>();
	Block->SetText(Content);
	Block->SetFont(Font(Face, Size, LetterSpacing));
	Block->SetColorAndOpacity(FSlateColor(Color));
	Block->SetVisibility(ESlateVisibility::HitTestInvisible);
	return Block;
}

void BSUI::AddShadow(UTextBlock* Block, float Strength)
{
	Block->SetShadowOffset(FVector2D(0.0, 2.0));
	Block->SetShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, Strength));
}

UImage* BSUI::Texture(UWidgetTree* Tree, UTexture2D* Source, const FLinearColor& Tint)
{
	UImage* Image = Tree->ConstructWidget<UImage>();
	Image->SetBrushFromTexture(Source);
	Image->SetColorAndOpacity(Tint);
	Image->SetVisibility(ESlateVisibility::HitTestInvisible);
	return Image;
}

UBorder* BSUI::Fill(UWidgetTree* Tree, const FLinearColor& Color)
{
	UBorder* Border = Tree->ConstructWidget<UBorder>();
	FSlateBrush Brush;
	Brush.DrawAs = ESlateBrushDrawType::Image;
	Border->SetBrush(Brush);
	Border->SetBrushColor(Color);
	Border->SetPadding(FMargin(0.f));
	return Border;
}

UCanvasPanelSlot* BSUI::Place(UCanvasPanel* Canvas, UWidget* Child, const FVector2D& Anchor, const FVector2D& Pivot, const FVector2D& Position, const FVector2D& Size)
{
	UCanvasPanelSlot* Slot = Canvas->AddChildToCanvas(Child);
	Slot->SetAnchors(FAnchors(static_cast<float>(Anchor.X), static_cast<float>(Anchor.Y)));
	Slot->SetAlignment(Pivot);
	Slot->SetPosition(Position);
	if (Size.IsZero()) { Slot->SetAutoSize(true); }
	else { Slot->SetSize(Size); }
	return Slot;
}

UCanvasPanelSlot* BSUI::Stretch(UCanvasPanel* Canvas, UWidget* Child, const FMargin& Offsets)
{
	UCanvasPanelSlot* Slot = Canvas->AddChildToCanvas(Child);
	Slot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
	Slot->SetOffsets(Offsets);
	return Slot;
}

FText BSUI::Duration(float Seconds)
{
	const int32 Total = FMath::Max(0, FMath::FloorToInt32(Seconds));
	const int32 Hours = Total / 3600, Minutes = Total / 60 % 60;
	return FText::FromString(Hours > 0 ? FString::Printf(TEXT("%d:%02d:%02d"), Hours, Minutes, Total % 60) : FString::Printf(TEXT("%d:%02d"), Minutes, Total % 60));
}

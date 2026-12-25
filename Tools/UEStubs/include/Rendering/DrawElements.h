// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Rendering/RenderingCommon.h"
#include "Layout/Geometry.h"
#include "Styling/SlateBrush.h"
#include "Fonts/SlateFontInfo.h"
class FSlateWindowElementList {};
class FSlateDrawElement { public: static void MakeBox(FSlateWindowElementList& ElementList, uint32 InLayer, const FPaintGeometry&, const FSlateBrush*, ESlateDrawEffect = ESlateDrawEffect::None, const FLinearColor& = FLinearColor::White); static void MakeText(FSlateWindowElementList&, uint32, const FPaintGeometry&, const FString&, const FSlateFontInfo&, ESlateDrawEffect = ESlateDrawEffect::None, const FLinearColor& = FLinearColor::White); static void MakeText(FSlateWindowElementList&, uint32, const FPaintGeometry&, const FText&, const FSlateFontInfo&, ESlateDrawEffect = ESlateDrawEffect::None, const FLinearColor& = FLinearColor::White);
	static void MakeLines(FSlateWindowElementList&, uint32, const FPaintGeometry&, TArray<FVector2D> Points, ESlateDrawEffect = ESlateDrawEffect::None, const FLinearColor& = FLinearColor::White, bool bAntialias = true, float Thickness = 1.0f); static void MakeLines(FSlateWindowElementList&, uint32, const FPaintGeometry&, TArray<FVector2f> Points, ESlateDrawEffect = ESlateDrawEffect::None, const FLinearColor& = FLinearColor::White, bool bAntialias = true, float Thickness = 1.0f); };

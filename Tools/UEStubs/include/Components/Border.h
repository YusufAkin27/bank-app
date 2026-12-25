// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/ContentWidget.h"
#include "Styling/SlateBrush.h"
class UTexture2D; class UMaterialInterface;
class UBorder : public UContentWidget { UE_STUB_CLASS(UBorder, UContentWidget) void SetContentColorAndOpacity(FLinearColor); void SetPadding(FMargin); void SetHorizontalAlignment(EHorizontalAlignment); void SetVerticalAlignment(EVerticalAlignment); void SetBrushColor(FLinearColor); void SetBrush(const FSlateBrush&); void SetBrushFromTexture(UTexture2D*); void SetBrushFromMaterial(UMaterialInterface*); };

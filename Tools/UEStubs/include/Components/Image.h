// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/Widget.h"
#include "Styling/SlateBrush.h"
class UTexture2D; class UMaterialInterface; class UMaterialInstanceDynamic; class UTexture;
class UImage : public UWidget { UE_STUB_CLASS(UImage, UWidget) void SetColorAndOpacity(FLinearColor); void SetOpacity(float); void SetDesiredSizeOverride(FVector2D); void SetBrushTintColor(FSlateColor); void SetBrushResourceObject(UObject*); virtual void SetBrush(const FSlateBrush&); const FSlateBrush& GetBrush() const; virtual void SetBrushFromTexture(UTexture2D*, bool bMatchSize = false); virtual void SetBrushFromMaterial(UMaterialInterface*); UMaterialInstanceDynamic* GetDynamicMaterial(); };

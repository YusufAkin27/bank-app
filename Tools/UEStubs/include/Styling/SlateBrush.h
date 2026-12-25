// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "Layout/Margin.h"
#include "Styling/SlateColor.h"
#include "Types/SlateVector2.h"
namespace ESlateBrushDrawType { enum Type : int { NoDrawType, Box, Border, Image, RoundedBox }; } namespace ESlateBrushTileType { enum Type : int { NoTile, Horizontal, Vertical, Both }; } namespace ESlateBrushRoundingType { enum Type : int { FixedRadius, HalfHeightRadius }; }
struct FSlateBrushOutlineSettings { FVector4 CornerRadii; FSlateColor Color; float Width; TEnumAsByte<ESlateBrushRoundingType::Type> RoundingType; uint8 bUseBrushTransparency : 1; FSlateBrushOutlineSettings(); FSlateBrushOutlineSettings(float); FSlateBrushOutlineSettings(FVector4, const FSlateColor&, float); };
struct FSlateBrush { static UScriptStruct* StaticStruct(); FSlateBrush(); virtual ~FSlateBrush(); uint8 bIsDynamicallyLoaded : 1; TEnumAsByte<ESlateBrushDrawType::Type> DrawAs; TEnumAsByte<ESlateBrushTileType::Type> Tiling; UE::Slate::FDeprecateVector2DResult ImageSize; FMargin Margin; FSlateColor TintColor; FSlateBrushOutlineSettings OutlineSettings; void SetResourceObject(UObject*); UObject* GetResourceObject() const; void SetImageSize(UE::Slate::FDeprecateVector2DParameter); UE::Slate::FDeprecateVector2DResult GetImageSize() const; bool HasUObject() const; bool operator==(const FSlateBrush&) const; private: TObjectPtr<UObject> ResourceObject; FName ResourceName; };
struct FSlateColorBrush : FSlateBrush { FSlateColorBrush(const FLinearColor&); }; struct FSlateRoundedBoxBrush : FSlateBrush { FSlateRoundedBoxBrush(const FSlateColor&, float); };

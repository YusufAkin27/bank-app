// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Rendering/PaintGeometry.h"
#include "Rendering/SlateLayoutTransform.h"
struct FGeometry { static UScriptStruct* StaticStruct(); FGeometry(); float Scale; UE::Slate::FDeprecateVector2DResult GetLocalSize() const; UE::Slate::FDeprecateVector2DResult GetAbsoluteSize() const; UE::Slate::FDeprecateVector2DResult GetAbsolutePosition() const; UE::Slate::FDeprecateVector2DResult AbsoluteToLocal(UE::Slate::FDeprecateVector2DParameter) const; UE::Slate::FDeprecateVector2DResult LocalToAbsolute(UE::Slate::FDeprecateVector2DParameter) const; bool IsUnderLocation(const UE::Slate::FDeprecateVector2DParameter&) const; FPaintGeometry ToPaintGeometry() const; FPaintGeometry ToPaintGeometry(const FSlateLayoutTransform&) const; FPaintGeometry ToPaintGeometry(const UE::Slate::FDeprecateVector2DParameter& InLocalSize, const FSlateLayoutTransform&) const; };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Types/SlateVector2.h"
struct FMargin { static UScriptStruct* StaticStruct(); float Left; float Top; float Right; float Bottom; FMargin(); FMargin(float); FMargin(float Horizontal, float Vertical); FMargin(float, float, float, float); FMargin(const FVector4&); UE::Slate::FDeprecateVector2DResult GetDesiredSize() const; };

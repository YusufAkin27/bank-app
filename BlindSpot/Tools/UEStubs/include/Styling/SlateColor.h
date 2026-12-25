// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
struct FSlateColor { static UScriptStruct* StaticStruct(); FSlateColor(); FSlateColor(const FLinearColor&); FSlateColor(const FColor&); FLinearColor GetSpecifiedColor() const; static FSlateColor UseForeground(); };

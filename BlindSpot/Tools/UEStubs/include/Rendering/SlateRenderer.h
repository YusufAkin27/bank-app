// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
class FSlateFontMeasure;
class FSlateRenderer { public: TSharedRef<FSlateFontMeasure> GetFontMeasureService() const; };

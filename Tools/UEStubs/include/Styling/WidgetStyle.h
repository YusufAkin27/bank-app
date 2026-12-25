// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Styling/SlateColor.h"
class FWidgetStyle { public: FLinearColor GetColorAndOpacityTint() const; FLinearColor GetForegroundColor() const; FWidgetStyle& BlendColorAndOpacityTint(const FLinearColor&); };

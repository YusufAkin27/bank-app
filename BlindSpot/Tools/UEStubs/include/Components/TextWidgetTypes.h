// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/Widget.h"
class UTextLayoutWidget : public UWidget { UE_STUB_CLASS(UTextLayoutWidget, UWidget) virtual void SetJustification(ETextJustify::Type); void SetAutoWrapText(bool); void SetWrapTextAt(float); void SetLineHeightPercentage(float); void SetMargin(const FMargin&); };

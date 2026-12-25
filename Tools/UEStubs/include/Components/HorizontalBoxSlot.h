// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/PanelSlot.h"
#include "Components/SlateWrapperTypes.h"
#include "Layout/Margin.h"
class UHorizontalBoxSlot : public UPanelSlot { UE_STUB_CLASS(UHorizontalBoxSlot, UPanelSlot) void SetPadding(FMargin); void SetSize(FSlateChildSize); void SetHorizontalAlignment(EHorizontalAlignment); void SetVerticalAlignment(EVerticalAlignment); };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/PanelSlot.h"
#include "Components/SlateWrapperTypes.h"
#include "Layout/Margin.h"
class UVerticalBoxSlot : public UPanelSlot { UE_STUB_CLASS(UVerticalBoxSlot, UPanelSlot) void SetPadding(FMargin); void SetSize(FSlateChildSize); void SetHorizontalAlignment(EHorizontalAlignment); void SetVerticalAlignment(EVerticalAlignment); };

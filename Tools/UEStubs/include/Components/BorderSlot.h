// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/PanelSlot.h"
#include "Layout/Margin.h"
#include "Types/SlateEnums.h"
class UBorderSlot : public UPanelSlot { UE_STUB_CLASS(UBorderSlot, UPanelSlot) void SetPadding(FMargin); void SetHorizontalAlignment(EHorizontalAlignment); void SetVerticalAlignment(EVerticalAlignment); };

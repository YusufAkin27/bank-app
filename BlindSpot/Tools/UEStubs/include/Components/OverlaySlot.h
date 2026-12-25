// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/PanelSlot.h"
#include "Layout/Margin.h"
#include "Types/SlateEnums.h"
class UOverlaySlot : public UPanelSlot { UE_STUB_CLASS(UOverlaySlot, UPanelSlot) void SetPadding(FMargin); void SetHorizontalAlignment(EHorizontalAlignment); void SetVerticalAlignment(EVerticalAlignment); };

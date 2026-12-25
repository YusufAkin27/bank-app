// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/PanelSlot.h"
#include "Layout/Margin.h"
#include "Widgets/Layout/Anchors.h"
class UCanvasPanelSlot : public UPanelSlot { UE_STUB_CLASS(UCanvasPanelSlot, UPanelSlot) void SetPosition(FVector2D); FVector2D GetPosition() const; void SetSize(FVector2D); FVector2D GetSize() const; void SetOffsets(FMargin); void SetAnchors(FAnchors); void SetAlignment(FVector2D); void SetAutoSize(bool); void SetZOrder(int32); };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/PanelWidget.h"
#include "Widgets/Layout/SScrollBox.h"
class UScrollBox : public UPanelWidget { UE_STUB_CLASS(UScrollBox, UPanelWidget) void SetConsumeMouseWheel(EConsumeMouseWheel); void SetOrientation(EOrientation); void SetScrollBarVisibility(ESlateVisibility); void SetAlwaysShowScrollbar(bool); void SetAllowOverscroll(bool); void SetScrollOffset(float); float GetScrollOffset() const; float GetScrollOffsetOfEnd() const; void ScrollToStart(); void ScrollToEnd(); void ScrollWidgetIntoView(UWidget*, bool AnimateScroll = true, EDescendantScrollDestination ScrollDestination = EDescendantScrollDestination::IntoView, float Padding = 0); void SetAnimateWheelScrolling(bool); };

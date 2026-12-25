// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/PanelWidget.h"
class UContentWidget : public UPanelWidget { UE_STUB_CLASS(UContentWidget, UPanelWidget) UPanelSlot* GetContentSlot() const; UPanelSlot* SetContent(UWidget* Content); UWidget* GetContent() const; };

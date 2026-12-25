// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/PanelWidget.h"
class UHorizontalBoxSlot;
class UHorizontalBox : public UPanelWidget { UE_STUB_CLASS(UHorizontalBox, UPanelWidget) UHorizontalBoxSlot* AddChildToHorizontalBox(UWidget* Content); };

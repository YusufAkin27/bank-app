// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/PanelWidget.h"
class UVerticalBoxSlot;
class UVerticalBox : public UPanelWidget { UE_STUB_CLASS(UVerticalBox, UPanelWidget) UVerticalBoxSlot* AddChildToVerticalBox(UWidget* Content); };

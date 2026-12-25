// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/PanelWidget.h"
class UOverlaySlot;
class UOverlay : public UPanelWidget { UE_STUB_CLASS(UOverlay, UPanelWidget) UOverlaySlot* AddChildToOverlay(UWidget* Content); };

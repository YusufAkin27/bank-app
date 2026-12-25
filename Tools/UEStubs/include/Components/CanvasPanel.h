// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/PanelWidget.h"
class UCanvasPanelSlot;
class UCanvasPanel : public UPanelWidget { UE_STUB_CLASS(UCanvasPanel, UPanelWidget) UCanvasPanelSlot* AddChildToCanvas(UWidget* Content); };

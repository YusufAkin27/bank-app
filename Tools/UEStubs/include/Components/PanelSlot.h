// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/Visual.h"
class UPanelWidget; class UWidget;
class UPanelSlot : public UVisual { UE_STUB_CLASS(UPanelSlot, UVisual) TObjectPtr<UPanelWidget> Parent; TObjectPtr<UWidget> Content; virtual void SynchronizeProperties(); };

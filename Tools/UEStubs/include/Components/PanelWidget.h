// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/Widget.h"
#include "Components/PanelSlot.h"
class UPanelWidget : public UWidget { UE_STUB_CLASS(UPanelWidget, UWidget) int32 GetChildrenCount() const; UWidget* GetChildAt(int32) const; TArray<UWidget*> GetAllChildren() const; int32 GetChildIndex(const UWidget*) const; bool HasChild(UWidget*) const; bool RemoveChildAt(int32); UPanelSlot* AddChild(UWidget* Content); bool RemoveChild(UWidget*); bool HasAnyChildren() const; virtual void ClearChildren(); protected: TArray<TObjectPtr<UPanelSlot>> Slots; };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "Components/Widget.h"
class UUserWidget;
class UWidgetTree : public UObject { UE_STUB_CLASS(UWidgetTree, UObject) TObjectPtr<UWidget> RootWidget; UWidget* FindWidget(const FName&) const; template<class T> T* ConstructWidget(TSubclassOf<UWidget> WidgetClass = T::StaticClass(), FName WidgetName = NAME_None) { static_assert(std::is_base_of_v<UWidget, T>); return nullptr; } bool RemoveWidget(UWidget*); };

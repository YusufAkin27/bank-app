// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Rendering/SlateRenderer.h"
#include "Widgets/SWidget.h"
#include "Input/Events.h"
class FSlateApplication { public: static FSlateApplication& Get(); static bool IsInitialized(); FSlateRenderer* GetRenderer() const; EUINavigationAction GetNavigationActionFromKey(const FKeyEvent&) const; UE::Slate::FDeprecateVector2DResult GetCursorPos() const; void SetAllUserFocusToGameViewport(EFocusCause = EFocusCause::SetDirectly); bool SetUserFocus(uint32, const TSharedPtr<SWidget>&, EFocusCause = EFocusCause::SetDirectly); void SetAllUserFocus(const TSharedPtr<SWidget>&, EFocusCause = EFocusCause::SetDirectly); double GetCurrentTime() const; };

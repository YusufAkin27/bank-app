// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Types/SlateEnums.h"
class SWidget;
class FReply { public: static FReply Handled(); static FReply Unhandled(); bool IsEventHandled() const; FReply& CaptureMouse(TSharedRef<SWidget>); FReply& ReleaseMouseCapture(); FReply& SetUserFocus(TSharedRef<SWidget>, EFocusCause = EFocusCause::SetDirectly, bool = false); FReply& ClearUserFocus(bool = false); FReply& UseHighPrecisionMouseMovement(TSharedRef<SWidget>); FReply& LockMouseToWidget(TSharedRef<SWidget>); };

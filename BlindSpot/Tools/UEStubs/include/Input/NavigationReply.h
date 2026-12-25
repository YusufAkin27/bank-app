// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Types/SlateEnums.h"
class SWidget;
class FNavigationReply { public: static FNavigationReply Explicit(TSharedPtr<SWidget>); static FNavigationReply Wrap(); static FNavigationReply Stop(); static FNavigationReply Escape(); };

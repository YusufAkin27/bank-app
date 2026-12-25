// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/ContentWidget.h"
class USizeBox : public UContentWidget { UE_STUB_CLASS(USizeBox, UContentWidget) void SetWidthOverride(float); void SetHeightOverride(float); void SetMinDesiredWidth(float); void SetMinDesiredHeight(float); void SetMaxDesiredWidth(float); void SetMaxDesiredHeight(float); void ClearWidthOverride(); void ClearHeightOverride(); };

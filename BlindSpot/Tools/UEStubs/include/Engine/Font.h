// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "Fonts/CompositeFont.h"
class UFont : public UObject { UE_STUB_CLASS(UFont, UObject) const FCompositeFont* GetCompositeFont() const; };

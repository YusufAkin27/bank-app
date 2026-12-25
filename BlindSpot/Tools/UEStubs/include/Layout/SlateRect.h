// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Types/SlateVector2.h"
class FSlateRect { public: float Left, Top, Right, Bottom; FSlateRect(); FSlateRect(float, float, float, float); UE::Slate::FDeprecateVector2DResult GetSize() const; };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Fonts/SlateFontInfo.h"
#include "Types/SlateVector2.h"
class FSlateFontMeasure { public: UE::Slate::FDeprecateVector2DResult Measure(FStringView, const FSlateFontInfo&, float FontScale = 1.0f) const; UE::Slate::FDeprecateVector2DResult Measure(const FText&, const FSlateFontInfo&, float FontScale = 1.0f) const; uint16 GetMaxCharacterHeight(const FSlateFontInfo&, float = 1.f) const; };

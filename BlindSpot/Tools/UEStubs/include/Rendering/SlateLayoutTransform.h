// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Types/SlateVector2.h"
class FSlateLayoutTransform { public: explicit FSlateLayoutTransform(float InScale = 1.0f, const UE::Slate::FDeprecateVector2DParameter& InTranslation = FVector2f(ForceInitToZero)); explicit FSlateLayoutTransform(const UE::Slate::FDeprecateVector2DParameter& InTranslation); };

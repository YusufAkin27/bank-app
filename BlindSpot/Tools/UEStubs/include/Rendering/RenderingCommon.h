// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Types/SlateVector2.h"
enum class EColorVisionDeficiency : uint8 { NormalVision, Deuteranope, Protanope, Tritanope };
enum class ESlateDrawEffect : uint8 { None = 0, NoBlending = 1, PreMultipliedAlpha = 2, NoGamma = 4, InvertAlpha = 8, NoPixelSnapping = 16, DisabledEffect = 32, IgnoreTextureAlpha = 64, ReverseGamma = 128 }; ENUM_CLASS_FLAGS(ESlateDrawEffect);

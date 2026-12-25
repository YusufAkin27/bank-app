// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Fonts/SlateFontInfo.h"
#include "Styling/SlateBrush.h"
class ISlateStyle { public: const FSlateBrush* GetBrush(const FName, const ANSICHAR* = nullptr) const; FSlateFontInfo GetFontStyle(const FName, const ANSICHAR* = nullptr) const; };
class FCoreStyle { public: static const ISlateStyle& Get(); static TSharedRef<const FCompositeFont> GetDefaultFont(); static FSlateFontInfo GetDefaultFontStyle(const FName InTypefaceFontName, const float InSize, const FFontOutlineSettings& = FFontOutlineSettings()); };

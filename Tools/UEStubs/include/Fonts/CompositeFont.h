// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
class UFontFace;
struct FFontData { FFontData(); explicit FFontData(const UObject* const InFontFaceAsset, const int32 InSubFaceIndex = 0); FFontData(FString InFontFilename, const int InHinting, const int InLoadingPolicy, const int32 = 0); };
struct FTypefaceEntry { FName Name; FFontData Font; FTypefaceEntry(); FTypefaceEntry(const FName&); };
struct FTypeface { TArray<FTypefaceEntry> Fonts; };
struct FCompositeFallbackFont { FTypeface Typeface; float ScalingFactor; }; struct FCompositeSubFont : FCompositeFallbackFont {};
struct FCompositeFont { FTypeface DefaultTypeface; FCompositeFallbackFont FallbackTypeface; TArray<FCompositeSubFont> SubTypefaces; };
struct FStandaloneCompositeFont : FCompositeFont { FStandaloneCompositeFont(); virtual ~FStandaloneCompositeFont(); };

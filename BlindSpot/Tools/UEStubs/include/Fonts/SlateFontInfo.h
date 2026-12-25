// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
struct FCompositeFont;
struct FFontOutlineSettings { int32 OutlineSize; FLinearColor OutlineColor; FFontOutlineSettings(); FFontOutlineSettings(int32, FLinearColor = FLinearColor::Black); };
struct FSlateFontInfo { static UScriptStruct* StaticStruct(); TObjectPtr<const UObject> FontObject; TObjectPtr<UObject> FontMaterial; FFontOutlineSettings OutlineSettings; TSharedPtr<const FCompositeFont> CompositeFont; FName TypefaceFontName; float Size; int32 LetterSpacing; float SkewAmount; FSlateFontInfo(); FSlateFontInfo(TSharedPtr<const FCompositeFont> InCompositeFont, const float InSize, const FName InTypefaceFontName = NAME_None, const FFontOutlineSettings& = FFontOutlineSettings()); FSlateFontInfo(const UObject* InFontObject, const float InSize, const FName InTypefaceFontName = NAME_None, const FFontOutlineSettings& = FFontOutlineSettings()); FSlateFontInfo(const FString& InFontName, float InSize); };

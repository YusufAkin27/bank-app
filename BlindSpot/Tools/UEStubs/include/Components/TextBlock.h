// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/TextWidgetTypes.h"
#include "Styling/SlateColor.h"
#include "Fonts/SlateFontInfo.h"
class UTextBlock : public UTextLayoutWidget { UE_STUB_CLASS(UTextBlock, UTextLayoutWidget) FText GetText() const; virtual void SetText(FText InText); void SetColorAndOpacity(FSlateColor); void SetOpacity(float); void SetShadowColorAndOpacity(FLinearColor); void SetShadowOffset(FVector2D); void SetFont(FSlateFontInfo); const FSlateFontInfo& GetFont() const; void SetMinDesiredWidth(float); };

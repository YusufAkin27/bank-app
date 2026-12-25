// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Widgets/DeclarativeSyntaxSupport.h"
class SLeafWidget : public SWidget { public: virtual int32 OnPaint(const FPaintArgs&, const FGeometry&, const FSlateRect&, FSlateWindowElementList&, int32, const FWidgetStyle&, bool) const override = 0; protected: virtual FVector2D ComputeDesiredSize(float) const override = 0; };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Types/SlateEnums.h"
#include "Layout/Geometry.h"
#include "Layout/Margin.h"
#include "Layout/SlateRect.h"
#include "Layout/Clipping.h"
#include "Input/Events.h"
#include "Input/Reply.h"
#include "Input/NavigationReply.h"
#include "Styling/WidgetStyle.h"
class FPaintArgs; class FSlateWindowElementList;
enum class EInvalidateWidgetReason : uint8 { None = 0, Layout = 1, Paint = 2, Volatility = 4 }; ENUM_CLASS_FLAGS(EInvalidateWidgetReason);
class SWidget : public TSharedFromThis<SWidget> { public: virtual ~SWidget(); virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const = 0; void SetCanTick(bool); void Invalidate(EInvalidateWidgetReason); void ForceVolatile(bool); virtual void Tick(const FGeometry&, const double, const float); virtual bool SupportsKeyboardFocus() const; UE::Slate::FDeprecateVector2DResult GetDesiredSize() const; void SetClipping(EWidgetClipping); void SlatePrepass(); protected: virtual FVector2D ComputeDesiredSize(float LayoutScaleMultiplier) const = 0; virtual bool ComputeVolatility() const; private: TArray<int> Children; };

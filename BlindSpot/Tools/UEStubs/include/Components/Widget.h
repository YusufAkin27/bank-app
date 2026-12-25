// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/Visual.h"
#include "Components/SlateWrapperTypes.h"
#include "Widgets/SWidget.h"
#include "Slate/WidgetTransform.h"
class UPanelSlot; class UPanelWidget; class UWidgetNavigation; class ULocalPlayer; class APlayerController; class UGameInstance;
class UWidget : public UVisual { UE_STUB_CLASS(UWidget, UVisual) TObjectPtr<UPanelSlot> Slot; TObjectPtr<UWidgetNavigation> Navigation; uint8 bIsVariable : 1;
	void SetVisibility(ESlateVisibility InVisibility); ESlateVisibility GetVisibility() const; bool IsVisible() const; void SetRenderOpacity(float); float GetRenderOpacity() const; void SetRenderTransform(FWidgetTransform); void SetRenderTransformAngle(float); void SetRenderTranslation(FVector2D); void SetRenderScale(FVector2D); void SetRenderTransformPivot(FVector2D); virtual void SetIsEnabled(bool); bool GetIsEnabled() const; void SetKeyboardFocus(); bool HasKeyboardFocus() const; void SetFocus(); void SetUserFocus(APlayerController*); bool HasUserFocus(APlayerController*) const; bool HasUserFocusedDescendants(APlayerController*) const; bool HasFocusedDescendants() const; bool HasAnyUserFocus() const; bool IsHovered() const; void SetNavigationRuleExplicit(EUINavigation, UWidget*); const FGeometry& GetCachedGeometry() const; const FGeometry& GetTickSpaceGeometry() const; const FGeometry& GetPaintSpaceGeometry() const; FVector2D GetDesiredSize() const; virtual void RemoveFromParent(); UPanelWidget* GetParent() const; TSharedRef<SWidget> TakeWidget(); TSharedPtr<SWidget> GetCachedWidget() const; virtual void SynchronizeProperties(); void SetClipping(EWidgetClipping); void ForceLayoutPrepass(); void InvalidateLayoutAndVolatility(); void ForceVolatile(bool); virtual ULocalPlayer* GetOwningLocalPlayer() const; virtual APlayerController* GetOwningPlayer() const; UGameInstance* GetGameInstance() const; virtual UWorld* GetWorld() const override; void SetToolTipText(const FText&);
#if WITH_EDITOR
	virtual const FText GetPaletteCategory();
#endif
protected: virtual TSharedRef<SWidget> RebuildWidget(); virtual void OnWidgetRebuilt(); TWeakPtr<SWidget> MyWidget; uint8 bIsEnabled : 1; ESlateVisibility Visibility; float RenderOpacity; FWidgetTransform RenderTransform; FVector2D RenderTransformPivot; EWidgetClipping Clipping; };

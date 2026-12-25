#pragma once

#include "Blueprint/UserWidget.h"
#include "CoreMinimal.h"
#include "Engine/GameInstance.h"
#include "UI/BSUIStyle.h"
#include "BSMenuPage.generated.h"

class UBSUISubsystem;
class UCanvasPanel;
class UPanelWidget;
class UScrollBox;
class USizeBox;
class UTextBlock;

/** One line of thin type: an action, or a setting with a value on the right. Highlight = keyboard focus, so mouse and pad share it. */
UCLASS(NotBlueprintable)
class UBSMenuEntry : public UUserWidget
{
	GENERATED_BODY()

public:
	UBSMenuEntry(const FObjectInitializer& Initializer);

	void Setup(const FText& InLabel, float InSize, bool bInEnabled);
	/** Turns the line into a setting. GetFraction may be empty (no bar). */
	void SetupValue(TFunction<FText()> InGetValue, TFunction<void(int32)> InStep, TFunction<float()> InGetFraction = nullptr);
	void RefreshValue();
	void SetLabel(const FText& InLabel);
	bool IsUsable() const { return bUsable; }

	TFunction<void()> OnChosen;
	TFunction<void()> OnHighlighted;
	/** The next focus change is made by code: no sound. */
	bool bSilentFocus = false;

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeTick(const FGeometry& Geometry, float DeltaTime) override;
	virtual void NativeOnMouseEnter(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply NativeOnMouseButtonUp(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply NativeOnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event) override;
	virtual FNavigationReply NativeOnNavigation(const FGeometry& Geometry, const FNavigationEvent& Event, const FNavigationReply& Default) override;
	virtual void NativeOnAddedToFocusPath(const FFocusEvent& Event) override;

private:
	void Choose();
	void Step(int32 Direction);
	void PlayUiSound(FName Cue) const;

	UPROPERTY(Transient) TObjectPtr<UTextBlock> Label;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> Value;
	UPROPERTY(Transient) TObjectPtr<USizeBox> Marker;
	UPROPERTY(Transient) TObjectPtr<USizeBox> Bar;

	FText LabelText;
	float Size = 20.f;
	float Highlight = 0.f;
	bool bUsable = true;
	TFunction<FText()> GetValue;
	TFunction<void(int32)> StepValue;
	TFunction<float()> GetFraction;
};

/** Full-screen page: fades in, keeps one entry focused, handles back, rebuilds itself when the language changes. */
UCLASS(Abstract, NotBlueprintable)
class UBSMenuPage : public UUserWidget
{
	GENERATED_BODY()

public:
	UBSMenuPage(const FObjectInitializer& Initializer);

	virtual bool PausesGame() const { return true; }
	/** Escape / B. */
	virtual void HandleBack();
	/** Deferred to the next frame, so an entry may ask for it from its own callback. */
	void RequestRebuild() { bRebuildWanted = true; }
	void RequestFocus() { bFocusWanted = true; }

protected:
	virtual void BuildPage(UCanvasPanel* Canvas) {}
	/** Backdrop over the 3D world; alpha 1 hides it. */
	virtual FLinearColor GetBackdrop() const { return FLinearColor(0.f, 0.f, 0.f, 0.82f); }

	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeTick(const FGeometry& Geometry, float DeltaTime) override;
	virtual FReply NativeOnPreviewKeyDown(const FGeometry& Geometry, const FKeyEvent& Event) override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) override;

	UBSMenuEntry* AddEntry(UPanelWidget* Parent, const FText& InLabel, float InSize, TFunction<void()> Action, bool bEnabled = true);
	UBSMenuEntry* AddBackEntry(UPanelWidget* Parent);
	void AddHeader(UCanvasPanel* Canvas, FName TitleKey);
	void ScrollWith(UScrollBox* Box, UBSMenuEntry* Entry);
	UBSUISubsystem* GetUI() const;

	template <typename T>
	T* Sub() const { return GetGameInstance() ? GetGameInstance()->GetSubsystem<T>() : nullptr; }

	/** Navigable lines in visual order; up and down wrap around. */
	UPROPERTY(Transient) TArray<TObjectPtr<UBSMenuEntry>> Entries;
	/** Entry to focus after the next build. */
	int32 FocusIndex = 0;

private:
	void Fill();
	void LinkEntries();

	UPROPERTY(Transient) TObjectPtr<UCanvasPanel> Root;
	float Appear = 0.f;
	bool bRebuildWanted = false;
	bool bFocusWanted = true;
};

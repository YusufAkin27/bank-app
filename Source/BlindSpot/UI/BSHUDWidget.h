#pragma once

#include "Blueprint/UserWidget.h"
#include "Components/Widget.h"
#include "CoreMinimal.h"
#include "BSHUDWidget.generated.h"

class SBSRing;
class UBorder;
class UImage;
class USizeBox;
class UTextBlock;

/** Thin circle that fills clockwise while an interaction is held. */
UCLASS()
class UBSRing : public UWidget
{
	GENERATED_BODY()

public:
	void SetProgress(float Progress01);
	virtual void ReleaseSlateResources(bool bReleaseChildren) override;

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;

private:
	TSharedPtr<SBSRing> Ring;
	float Progress = 0.f;
};

/** Text line that fades in, waits and fades out. */
struct FBSTimedLine
{
	FName Key;
	float Remaining = 0.f;
	float Alpha = 0.f;

	void Show(FName InKey, float Seconds) { Key = InKey; Remaining = Seconds; }
	/** Returns true while something has to be drawn. */
	bool Advance(float DeltaTime, float FadeSeconds);
};

/** Nearly invisible: each element appears only while it says something. */
UCLASS(NotBlueprintable)
class UBSHUDWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	void ShowSubtitle(FName Key, float Seconds);
	void ShowObjective(FName Key);
	void ShowNotice(FName Key, float Seconds);
	void SetPrompt(const FText& Text);
	void SetHoldProgress(float Progress01);
	void RefreshTexts();

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeTick(const FGeometry& Geometry, float DeltaTime) override;

private:
	void PollPlayer();

	UPROPERTY(Transient) TObjectPtr<UImage> Dot;
	UPROPERTY(Transient) TObjectPtr<UBSRing> Ring;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> Prompt;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> Objective;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> Notice;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> Subtitle;
	UPROPERTY(Transient) TObjectPtr<UBorder> SubtitleBack;
	UPROPERTY(Transient) TObjectPtr<USizeBox> BatteryFill;
	UPROPERTY(Transient) TObjectPtr<UBorder> Battery;
	UPROPERTY(Transient) TObjectPtr<UImage> Vignette;

	FBSTimedLine SubtitleLine;
	FBSTimedLine ObjectiveLine;
	FBSTimedLine NoticeLine;
	bool bPrompt = false;
	float PromptAlpha = 0.f;
	float BatteryAlpha = 0.f;
	float BatterySeconds = 0.f;
	float BatteryLevel = 1.f;
	float Hurt = 0.f;
	float Fear = 0.f;
	float HurtTarget = 0.f;
	float FearTarget = 0.f;
	float PollDelay = 0.f;
};

/** Above everything: black fade and title cards. */
UCLASS(NotBlueprintable)
class UBSOverlayWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	void SetFade(float Alpha);
	void FadeTo(float Alpha, float Seconds);
	void ShowTitle(FName TitleKey, FName SubKey, float Seconds);
	void RefreshTexts();

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeTick(const FGeometry& Geometry, float DeltaTime) override;

private:
	UPROPERTY(Transient) TObjectPtr<UBorder> Black;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> Title;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> Sub;

	float Fade = 0.f;
	float FadeTarget = 0.f;
	float FadeSpeed = 0.f;
	FBSTimedLine TitleLine;
	FName SubTitleKey;
	float TitleTotal = 1.f;
};

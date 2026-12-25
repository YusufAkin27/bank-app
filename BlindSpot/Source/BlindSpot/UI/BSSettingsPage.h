#pragma once

#include "CoreMinimal.h"
#include "UI/BSMenuPage.h"
#include "UI/BSSettingsSubsystem.h"
#include "BSSettingsPage.generated.h"

class UBSInputConfig;

/** All options. The first line switches the section (also Q / E, LB / RB); every change is applied at once and saved on leaving. */
UCLASS()
class UBSSettingsPage : public UBSMenuPage
{
	GENERATED_BODY()

protected:
	virtual void BuildPage(UCanvasPanel* Canvas) override;
	virtual void NativeDestruct() override;
	virtual FReply NativeOnPreviewKeyDown(const FGeometry& Geometry, const FKeyEvent& Event) override;
	virtual FReply NativeOnPreviewMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FLinearColor GetBackdrop() const override { return FLinearColor(0.f, 0.f, 0.f, bSeeWorld ? 0.35f : 0.86f); }

private:
	void BuildDisplay();
	void BuildGraphics();
	void BuildAudio();
	void BuildAccessibility();
	void BuildControls();
	void BuildLanguage();
	void SwitchSection(int32 Direction);

	// Row builders. DescKey is "<Key>_Desc" and optional.
	UBSMenuEntry* AddRow(FName Key, TFunction<FText()> Get, TFunction<void(int32)> Step, TFunction<float()> Fraction = nullptr, bool bEnabled = true);
	void AddToggle(FName Key, bool FBSUserSettings::* Member, bool bEnabled = true);
	void AddLevel(FName Key, int32 FBSUserSettings::* Member);
	void AddSlider(FName Key, TFunction<float&(FBSUserSettings&)> Access, float Min, float Max, float Step, bool bPercent);
	void AddButton(FName Key, TFunction<void()> Action);
	/** ValueKeys are the names of the options, in enum order. */
	template <typename TEnum>
	void AddChoice(FName Key, TEnum FBSUserSettings::* Member, TArray<FName> ValueKeys);

	const FBSUserSettings& Current() const;
	void Edit(TFunctionRef<void(FBSUserSettings&)> Change);
	void RefreshRows();

	UBSInputConfig* GetInput() const;
	static FText KeyName(const FKey& Key);
	void FinishCapture(const FKey& Key);

	UPROPERTY(Transient) TObjectPtr<UScrollBox> List;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> Description;
	int32 Section = 0;
	/** Light backdrop on the display section: brightness needs a view of the scene. */
	bool bSeeWorld = true;

	TArray<FIntPoint> Resolutions;
	FIntPoint WantedResolution = FIntPoint::ZeroValue;
	int32 WantedWindowMode = INDEX_NONE;

	FName Capturing;
	bool bGamepadKeys = false;
};

/** "Keep these display settings?" with a countdown, so an unusable mode undoes itself. */
UCLASS()
class UBSVideoConfirmPage : public UBSMenuPage
{
	GENERATED_BODY()

public:
	virtual void HandleBack() override;

protected:
	virtual void BuildPage(UCanvasPanel* Canvas) override;
	virtual void NativeTick(const FGeometry& Geometry, float DeltaTime) override;
	virtual FLinearColor GetBackdrop() const override { return FLinearColor(0.f, 0.f, 0.f, 0.94f); }

private:
	UPROPERTY(Transient) TObjectPtr<UTextBlock> Countdown;
	float Remaining = 15.f;
	bool bDecided = false;
};

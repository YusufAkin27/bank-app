// Pages outside the story: main menu, pause, slots, chapters, extras, credits, death, end of the demo.
#pragma once

#include "CoreMinimal.h"
#include "UI/BSMenuPage.h"
#include "BSMenuPages.generated.h"

class UVerticalBox;

UCLASS()
class UBSMainMenuPage : public UBSMenuPage
{
	GENERATED_BODY()

public:
	virtual void HandleBack() override {}

protected:
	virtual void BuildPage(UCanvasPanel* Canvas) override;
	virtual FLinearColor GetBackdrop() const override { return FLinearColor::Transparent; }
};

UCLASS()
class UBSPausePage : public UBSMenuPage
{
	GENERATED_BODY()

protected:
	virtual void BuildPage(UCanvasPanel* Canvas) override;
	virtual FLinearColor GetBackdrop() const override { return FLinearColor(0.f, 0.f, 0.f, 0.72f); }
};

/** Yes / no question in front of anything that throws progress away. */
UCLASS()
class UBSConfirmPage : public UBSMenuPage
{
	GENERATED_BODY()

public:
	void Ask(FName InQuestion, TFunction<void()> InOnYes);

protected:
	virtual void BuildPage(UCanvasPanel* Canvas) override;
	virtual FLinearColor GetBackdrop() const override { return FLinearColor(0.f, 0.f, 0.f, 0.9f); }

private:
	FName Question;
	TFunction<void()> OnYes;
};

UCLASS()
class UBSSlotsPage : public UBSMenuPage
{
	GENERATED_BODY()

public:
	void SetSaving(bool bInSaving) { bSaving = bInSaving; }

protected:
	virtual void BuildPage(UCanvasPanel* Canvas) override;

private:
	void Use(int32 SlotIndex, bool bOccupied);

	/** Keeps the pictures of the listed slots alive. */
	UPROPERTY(Transient) TArray<TObjectPtr<UTexture2D>> Thumbnails;
	bool bSaving = false;
	FName Message;
};

UCLASS()
class UBSChaptersPage : public UBSMenuPage
{
	GENERATED_BODY()

protected:
	virtual void BuildPage(UCanvasPanel* Canvas) override;
};

/** Documents read in any run, endings found, and the music. */
UCLASS()
class UBSExtrasPage : public UBSMenuPage
{
	GENERATED_BODY()

protected:
	virtual void BuildPage(UCanvasPanel* Canvas) override;
	virtual void NativeDestruct() override;

private:
	void PlayTrack(FName Cue);
	FName Playing;
};

UCLASS()
class UBSCreditsPage : public UBSMenuPage
{
	GENERATED_BODY()

protected:
	virtual void BuildPage(UCanvasPanel* Canvas) override;
	virtual void NativeTick(const FGeometry& Geometry, float DeltaTime) override;
	virtual FLinearColor GetBackdrop() const override { return FLinearColor(0.f, 0.f, 0.f, 0.94f); }

private:
	UPROPERTY(Transient) TObjectPtr<UVerticalBox> Roll;
	float Offset = 0.f;
};

UCLASS()
class UBSDeathPage : public UBSMenuPage
{
	GENERATED_BODY()

public:
	virtual void HandleBack() override {}

protected:
	virtual void BuildPage(UCanvasPanel* Canvas) override;
	virtual FLinearColor GetBackdrop() const override { return FLinearColor(0.f, 0.f, 0.f, 0.97f); }
};

UCLASS()
class UBSDemoCompletePage : public UBSMenuPage
{
	GENERATED_BODY()

public:
	virtual void HandleBack() override {}

protected:
	virtual void BuildPage(UCanvasPanel* Canvas) override;
	virtual FLinearColor GetBackdrop() const override { return FLinearColor::Black; }
};

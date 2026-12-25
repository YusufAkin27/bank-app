#pragma once

#include "CoreMinimal.h"
#include "Core/BSTypes.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Subsystems/WorldSubsystem.h"
#include "Templates/SubclassOf.h"
#include "BSUISubsystem.generated.h"

class ABSPlayerController;
class UBSHUDWidget;
class UBSMenuPage;
class UBSOverlayWidget;

/** Owns the HUD, the fade/title overlay and a stack of full-screen pages. Only the top page is visible. */
UCLASS()
class BLINDSPOT_API UBSUISubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	static UBSUISubsystem* Get(const UObject* WorldContext);

	void ShowSubtitle(FName Key, float Seconds);
	void ShowObjective(FName Key);
	void ShowPrompt(const FText& Text);
	void HidePrompt();
	/** 0..1; 0 hides the ring. */
	void ShowHoldProgress(float Progress01);
	void OpenDocument(FName DocId);
	void OpenInspect(FName ItemId);
	void ToggleInventory();
	void ToggleJournal();
	void ToggleMap();
	void TogglePause();
	void OpenMainMenu();
	/** Alpha 1 = black. Keeps its value across map travel. */
	void FadeTo(float Alpha, float Seconds);
	void ShowTitleCard(FName TitleKey, FName SubKey, float Seconds);
	void ShowDemoComplete();
	void ShowDeath();
	bool IsAnyMenuOpen() const;
	void CloseAll();

	/** Brief line at the lower left ("Kaydedildi"). */
	void ShowNotice(FName Key, float Seconds = 2.5f);

	// Used by the pages.
	/** Creates the page and hides the one below. Configure it, then call ShowTop. */
	UBSMenuPage* PushPage(TSubclassOf<UBSMenuPage> PageClass);
	void ShowTop();
	void PopPage();
	ABSPlayerController* GetPlayerController() const;
	/** Drops the widgets of the previous map and builds the HUD of this one. */
	void HandleWorldBeginPlay(UWorld& World);

private:
	void HandleLanguageChanged();
	void TogglePage(TSubclassOf<UBSMenuPage> PageClass);
	bool CanOpenGamePage() const;
	void UpdateInputMode();
	UBSHUDWidget* GetHUD();
	UBSOverlayWidget* GetOverlay();

	UPROPERTY(Transient) TObjectPtr<UBSHUDWidget> HUD;
	UPROPERTY(Transient) TObjectPtr<UBSOverlayWidget> Overlay;
	UPROPERTY(Transient) TArray<TObjectPtr<UBSMenuPage>> Pages;
	/** Keeps style assets loaded for BSUI::Font. */
	UPROPERTY(Transient) TArray<TObjectPtr<UObject>> StyleAssets;

	bool bUIMode = false;
	float FadeAlpha = 0.f;
	FDelegateHandle LanguageHandle;
};

/** Tells the game-instance UI and settings that a game world starts. */
UCLASS()
class UBSUIWorldHook : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
};

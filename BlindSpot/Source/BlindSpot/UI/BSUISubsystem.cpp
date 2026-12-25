#include "UI/BSUISubsystem.h"

#include "Audio/BSAudioSubsystem.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Player/BSPlayerCharacter.h"
#include "Player/BSPlayerController.h"
#include "Save/BSSaveSubsystem.h"
#include "UI/BSGamePages.h"
#include "UI/BSHUDWidget.h"
#include "UI/BSLocalization.h"
#include "UI/BSMenuPages.h"
#include "UI/BSSettingsSubsystem.h"
#include "UI/BSUIStyle.h"

namespace
{
	constexpr int32 HudLayer = 0;
	constexpr int32 PageLayer = 20;
	constexpr int32 OverlayLayer = 100;
}

void UBSUISubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Collection.InitializeDependency(UBSSettingsSubsystem::StaticClass());
	for (UObject* Asset : BSUI::LoadFonts()) { StyleAssets.Add(Asset); }
	LanguageHandle = BSLoc::OnLanguageChanged().AddUObject(this, &UBSUISubsystem::HandleLanguageChanged);
}

void UBSUISubsystem::Deinitialize()
{
	BSLoc::OnLanguageChanged().Remove(LanguageHandle);
	Pages.Reset();
	HUD = nullptr;
	Overlay = nullptr;
	BSUI::Release();
	Super::Deinitialize();
}

UBSUISubsystem* UBSUISubsystem::Get(const UObject* WorldContext)
{
	const UGameInstance* Game = UGameplayStatics::GetGameInstance(WorldContext);
	return Game ? Game->GetSubsystem<UBSUISubsystem>() : nullptr;
}

ABSPlayerController* UBSUISubsystem::GetPlayerController() const
{
	return Cast<ABSPlayerController>(UGameplayStatics::GetPlayerController(GetGameInstance(), 0));
}

void UBSUISubsystem::HandleWorldBeginPlay(UWorld& World)
{
	if (World.GetGameInstance() != GetGameInstance()) { return; }
	for (UBSMenuPage* Page : Pages) { if (Page) { Page->RemoveFromParent(); } }
	Pages.Reset();
	if (HUD) { HUD->RemoveFromParent(); }
	if (Overlay) { Overlay->RemoveFromParent(); }
	HUD = nullptr;
	Overlay = nullptr;
	bUIMode = false;
	if (UBSAudioSubsystem* Audio = GetGameInstance()->GetSubsystem<UBSAudioSubsystem>()) { Audio->StopLoop(TEXT("Mus_Menu"), 1.f); } // The menu page starts it again.
	GetHUD();
	GetOverlay();
}

UBSHUDWidget* UBSUISubsystem::GetHUD()
{
	ABSPlayerController* Controller = HUD ? nullptr : GetPlayerController();
	if (Controller)
	{
		HUD = CreateWidget<UBSHUDWidget>(Controller, UBSHUDWidget::StaticClass());
		if (HUD)
		{
			HUD->SetVisibility(ESlateVisibility::HitTestInvisible);
			HUD->AddToViewport(HudLayer);
		}
	}
	return HUD;
}

UBSOverlayWidget* UBSUISubsystem::GetOverlay()
{
	ABSPlayerController* Controller = Overlay ? nullptr : GetPlayerController();
	if (Controller)
	{
		Overlay = CreateWidget<UBSOverlayWidget>(Controller, UBSOverlayWidget::StaticClass());
		if (Overlay)
		{
			Overlay->SetFade(FadeAlpha);
			Overlay->SetVisibility(ESlateVisibility::HitTestInvisible);
			Overlay->AddToViewport(OverlayLayer);
		}
	}
	return Overlay;
}

void UBSUISubsystem::HandleLanguageChanged()
{
	if (HUD) { HUD->RefreshTexts(); }
	if (Overlay) { Overlay->RefreshTexts(); }
	for (UBSMenuPage* Page : Pages) { if (Page) { Page->RequestRebuild(); } }
}

// ---- HUD ------------------------------------------------------------------------------------------------------

void UBSUISubsystem::ShowSubtitle(FName Key, float Seconds) { if (UBSHUDWidget* Widget = GetHUD()) { Widget->ShowSubtitle(Key, Seconds); } }
void UBSUISubsystem::ShowObjective(FName Key) { if (UBSHUDWidget* Widget = GetHUD()) { Widget->ShowObjective(Key); } }
void UBSUISubsystem::ShowPrompt(const FText& Text) { if (UBSHUDWidget* Widget = GetHUD()) { Widget->SetPrompt(Text); } }
void UBSUISubsystem::HidePrompt() { if (HUD) { HUD->SetPrompt(FText::GetEmpty()); } }
void UBSUISubsystem::ShowHoldProgress(float Progress01) { if (UBSHUDWidget* Widget = GetHUD()) { Widget->SetHoldProgress(Progress01); } }
void UBSUISubsystem::ShowNotice(FName Key, float Seconds) { if (UBSHUDWidget* Widget = GetHUD()) { Widget->ShowNotice(Key, Seconds); } }

void UBSUISubsystem::FadeTo(float Alpha, float Seconds)
{
	FadeAlpha = FMath::Clamp(Alpha, 0.f, 1.f);
	if (UBSOverlayWidget* Widget = GetOverlay()) { Widget->FadeTo(FadeAlpha, Seconds); }
}

void UBSUISubsystem::ShowTitleCard(FName TitleKey, FName SubKey, float Seconds)
{
	if (UBSOverlayWidget* Widget = GetOverlay()) { Widget->ShowTitle(TitleKey, SubKey, Seconds); }
}

// ---- Pages ----------------------------------------------------------------------------------------------------

bool UBSUISubsystem::IsAnyMenuOpen() const { return Pages.Num() > 0; }

UBSMenuPage* UBSUISubsystem::PushPage(TSubclassOf<UBSMenuPage> PageClass)
{
	ABSPlayerController* Controller = GetPlayerController();
	if (!Controller || !PageClass) { return nullptr; }
	UBSMenuPage* Page = CreateWidget<UBSMenuPage>(Controller, PageClass);
	if (!Page) { return nullptr; }
	if (Pages.Num() > 0) { Pages.Last()->SetVisibility(ESlateVisibility::Collapsed); }
	Pages.Add(Page);
	UpdateInputMode();
	return Page; // Added to the viewport by the caller through ShowTop, after it has been configured.
}

void UBSUISubsystem::ShowTop()
{
	if (Pages.Num() > 0 && !Pages.Last()->IsInViewport()) { Pages.Last()->AddToViewport(PageLayer + Pages.Num()); }
}

void UBSUISubsystem::PopPage()
{
	if (Pages.Num() == 0) { return; }
	Pages.Pop()->RemoveFromParent();
	if (Pages.Num() > 0)
	{
		Pages.Last()->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		Pages.Last()->RequestRebuild(); // Slots, documents or language may have changed underneath.
	}
	UpdateInputMode();
}

void UBSUISubsystem::CloseAll()
{
	for (UBSMenuPage* Page : Pages) { if (Page) { Page->RemoveFromParent(); } }
	Pages.Reset();
	UpdateInputMode();
}

void UBSUISubsystem::UpdateInputMode()
{
	const bool bUI = Pages.Num() > 0;
	if (HUD) { HUD->SetVisibility(bUI ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible); }
	ABSPlayerController* Controller = GetPlayerController();
	if (!Controller) { return; }
	if (bUI != bUIMode)
	{
		bUIMode = bUI;
		Controller->SetUIMode(bUI);
	}
	const bool bPause = Controller->GetPawn() && Pages.ContainsByPredicate([](const UBSMenuPage* Page) { return Page && Page->PausesGame(); });
	if (UGameplayStatics::IsGamePaused(Controller) != bPause) { UGameplayStatics::SetGamePaused(Controller, bPause); }
}

bool UBSUISubsystem::CanOpenGamePage() const
{
	const ABSPlayerController* Controller = GetPlayerController();
	const ABSPlayerCharacter* Player = Controller ? Cast<ABSPlayerCharacter>(Controller->GetPawn()) : nullptr;
	return Player && Player->GetHealth() > 0.f && FadeAlpha < 0.5f;
}

void UBSUISubsystem::TogglePage(TSubclassOf<UBSMenuPage> PageClass)
{
	if (Pages.Num() > 0)
	{
		// Same screen closes; another game screen replaces it; pause, death and end pages stay.
		const bool bSame = Pages[0]->IsA(PageClass);
		if (!bSame && !Pages[0]->IsA<UBSGamePage>()) { return; }
		CloseAll();
		if (bSame) { return; }
	}
	if (!CanOpenGamePage()) { return; }
	PushPage(PageClass);
	ShowTop();
}

void UBSUISubsystem::ToggleInventory() { TogglePage(UBSInventoryPage::StaticClass()); }
void UBSUISubsystem::ToggleJournal() { TogglePage(UBSJournalPage::StaticClass()); }
void UBSUISubsystem::ToggleMap() { TogglePage(UBSMapPage::StaticClass()); }

void UBSUISubsystem::TogglePause()
{
	if (Pages.Num() > 0)
	{
		Pages.Last()->HandleBack();
		return;
	}
	if (!CanOpenGamePage()) { return; }
	PushPage(UBSPausePage::StaticClass());
	ShowTop();
}

void UBSUISubsystem::OpenMainMenu()
{
	CloseAll();
	if (UBSSaveSubsystem* Saves = GetGameInstance()->GetSubsystem<UBSSaveSubsystem>()) { Saves->BeginNewGame(); } // Nothing of the last run may leak into the next.
	PushPage(UBSMainMenuPage::StaticClass());
	ShowTop();
}

void UBSUISubsystem::OpenDocument(FName DocId)
{
	if (DocId.IsNone()) { return; }
	if (UBSDocumentPage* Page = Cast<UBSDocumentPage>(PushPage(UBSDocumentPage::StaticClass())))
	{
		Page->SetDocument(DocId);
		ShowTop();
	}
}

void UBSUISubsystem::OpenInspect(FName ItemId)
{
	if (ItemId.IsNone()) { return; }
	if (UBSInspectPage* Page = Cast<UBSInspectPage>(PushPage(UBSInspectPage::StaticClass())))
	{
		Page->SetItem(ItemId);
		ShowTop();
	}
}

void UBSUISubsystem::ShowDemoComplete()
{
	if (UBSSaveSubsystem* Saves = GetGameInstance()->GetSubsystem<UBSSaveSubsystem>()) { Saves->RecordDemoCompleted(); }
	CloseAll();
	PushPage(UBSDemoCompletePage::StaticClass());
	ShowTop();
	// The director has usually faded to black; the page brings its own background.
	FadeTo(0.f, 1.5f);
}

void UBSUISubsystem::ShowDeath()
{
	CloseAll();
	PushPage(UBSDeathPage::StaticClass());
	ShowTop();
	FadeTo(0.f, 1.f);
}

// ---- World hook -----------------------------------------------------------------------------------------------

bool UBSUIWorldHook::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UBSUIWorldHook::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	UGameInstance* Game = InWorld.GetGameInstance();
	if (!Game) { return; }
	if (UBSUISubsystem* UI = Game->GetSubsystem<UBSUISubsystem>()) { UI->HandleWorldBeginPlay(InWorld); }
	if (UBSSettingsSubsystem* Settings = Game->GetSubsystem<UBSSettingsSubsystem>()) { Settings->Apply(); }
}

#include "Player/BSPlayerController.h"

#include "Camera/PlayerCameraManager.h"
#include "Core/BSCheatManager.h"
#include "Engine/GameInstance.h"
#include "Engine/LocalPlayer.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "Player/BSInputConfig.h"
#include "Player/BSPlayerCharacter.h"
#include "TimerManager.h"
#include "UI/BSUISubsystem.h"

namespace BSController
{
	const FName UILock(TEXT("UI"));
	constexpr float BagGestureSeconds = 0.28f;
}

ABSPlayerController::ABSPlayerController()
{
	CheatClass = UBSCheatManager::StaticClass();
}

void ABSPlayerController::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	InputConfig = NewObject<UBSInputConfig>(this, TEXT("InputConfig"), RF_Transient);
	InputConfig->Initialize();
	InputConfig->OnBindingsChanged.AddUObject(this, &ABSPlayerController::HandleBindingsChanged);
}

void ABSPlayerController::BeginPlay()
{
	Super::BeginPlay();
	if (PlayerCameraManager)
	{
		PlayerCameraManager->ViewPitchMin = -80.f;
		PlayerCameraManager->ViewPitchMax = 80.f;
	}
	ApplyMappingContext();
	SetUIMode(bUIMode);
}

void ABSPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();
	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(InputComponent);
	if (!ensureMsgf(Input, TEXT("DefaultInput.ini must set EnhancedInputComponent as the input component class."))) { return; }

	Input->BindAction(InputConfig->GetAction(BSInput::Pause), ETriggerEvent::Started, this, &ABSPlayerController::HandlePause);
	Input->BindAction(InputConfig->GetAction(BSInput::Inventory), ETriggerEvent::Started, this, &ABSPlayerController::HandleInventory);
	Input->BindAction(InputConfig->GetAction(BSInput::Journal), ETriggerEvent::Started, this, &ABSPlayerController::HandleJournal);
	Input->BindAction(InputConfig->GetAction(BSInput::Map), ETriggerEvent::Started, this, &ABSPlayerController::HandleMap);
}

void ABSPlayerController::OnPossess(APawn* InPawn)
{
	Super::OnPossess(InPawn);
	if (ABSPlayerCharacter* Player = GetBSCharacter()) { Player->SetInputLocked(bUIMode, BSController::UILock); }
}

void ABSPlayerController::ApplyMappingContext()
{
	const ULocalPlayer* LocalPlayer = GetLocalPlayer();
	UEnhancedInputLocalPlayerSubsystem* Subsystem = LocalPlayer ? LocalPlayer->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>() : nullptr;
	if (Subsystem)
	{
		// The subsystem outlives map changes; contexts of the previous controller must go.
		Subsystem->ClearAllMappings();
		Subsystem->AddMappingContext(InputConfig->GetContext(), 0);
	}
}

void ABSPlayerController::HandleBindingsChanged()
{
	const ULocalPlayer* LocalPlayer = GetLocalPlayer();
	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = LocalPlayer ? LocalPlayer->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>() : nullptr)
	{
		FModifyContextOptions Options;
		Options.bForceImmediately = true;   // the game is usually paused while keys are rebound
		Subsystem->RequestRebuildControlMappings(Options);
	}
}

UBSUISubsystem* ABSPlayerController::GetUI() const
{
	const UGameInstance* GameInstance = GetGameInstance();
	return GameInstance ? GameInstance->GetSubsystem<UBSUISubsystem>() : nullptr;
}

ABSPlayerCharacter* ABSPlayerController::GetBSCharacter() const
{
	return Cast<ABSPlayerCharacter>(GetPawn());
}

bool ABSPlayerController::CanOpenScreens() const
{
	const ABSPlayerCharacter* Player = GetBSCharacter();
	return Player && Player->GetHealth() > 0.f && (bUIMode || !Player->IsInputLocked());
}

void ABSPlayerController::SetUIMode(bool bUI)
{
	bUIMode = bUI;
	bShowMouseCursor = bUI;
	if (bUI)
	{
		// GameAndUI keeps Esc / Tab / J / M reaching this controller when no widget handles them.
		FInputModeGameAndUI Mode;
		Mode.SetHideCursorDuringCapture(false);
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::LockInFullscreen);
		SetInputMode(Mode);
	}
	else
	{
		SetInputMode(FInputModeGameOnly());
		GetWorldTimerManager().ClearTimer(BagTimer);
	}
	if (ABSPlayerCharacter* Player = GetBSCharacter())
	{
		Player->SetInputLocked(bUI, BSController::UILock);
		if (!bUI) { Player->SetBagGesture(false); }
	}
}

void ABSPlayerController::HandlePause()
{
	UBSUISubsystem* UI = GetUI();
	const ABSPlayerCharacter* Player = GetBSCharacter();
	// Pause stays available during cinematics, but not on the main menu or after death.
	if (UI && Player && Player->GetHealth() > 0.f) { UI->TogglePause(); }
}

void ABSPlayerController::HandleInventory()
{
	UBSUISubsystem* UI = GetUI();
	if (!UI || !CanOpenScreens()) { return; }

	ABSPlayerCharacter* Player = GetBSCharacter();
	if (UI->IsAnyMenuOpen() || Player->IsHidden_BS() || Player->IsSeated())
	{
		UI->ToggleInventory();
		return;
	}
	if (GetWorldTimerManager().IsTimerActive(BagTimer)) { return; }
	Player->SetBagGesture(true);
	GetWorldTimerManager().SetTimer(BagTimer, this, &ABSPlayerController::OpenInventoryNow, BSController::BagGestureSeconds, false);
}

void ABSPlayerController::OpenInventoryNow()
{
	UBSUISubsystem* UI = GetUI();
	if (UI && CanOpenScreens() && !UI->IsAnyMenuOpen()) { UI->ToggleInventory(); }
	else if (ABSPlayerCharacter* Player = GetBSCharacter()) { Player->SetBagGesture(false); }
}

void ABSPlayerController::HandleJournal()
{
	UBSUISubsystem* UI = GetUI();
	if (UI && CanOpenScreens()) { UI->ToggleJournal(); }
}

void ABSPlayerController::HandleMap()
{
	UBSUISubsystem* UI = GetUI();
	if (UI && CanOpenScreens()) { UI->ToggleMap(); }
}

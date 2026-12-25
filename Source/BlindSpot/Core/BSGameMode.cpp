#include "Core/BSGameMode.h"

#include "BlindSpot.h"
#include "Core/BSGameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerStart.h"
#include "Kismet/GameplayStatics.h"
#include "Player/BSPlayerCharacter.h"
#include "Player/BSPlayerController.h"
#include "Save/BSSaveSubsystem.h"
#include "TimerManager.h"
#include "UI/BSUISubsystem.h"

ABSGameMode::ABSGameMode()
{
	DefaultPawnClass = ABSPlayerCharacter::StaticClass();
	PlayerControllerClass = ABSPlayerController::StaticClass();
}

bool ABSGameMode::IsMenuMap() const
{
	return UGameplayStatics::GetCurrentLevelName(this, true) == TEXT("L_MainMenu");
}

UClass* ABSGameMode::GetDefaultPawnClassForController_Implementation(AController* InController)
{
	// Without a pawn class the engine leaves the controller free for the menu camera.
	return IsMenuMap() ? nullptr : Super::GetDefaultPawnClassForController_Implementation(InController);
}

AActor* ABSGameMode::ChoosePlayerStart_Implementation(AController* Player)
{
	const UBSGameInstance* GameInstance = GetGameInstance<UBSGameInstance>();
	FName Tag = GameInstance ? GameInstance->PendingStartTag : NAME_None;

	APlayerStart* MapDefault = nullptr;
	static const FName Defaults[] = { TEXT("CP_Road"), TEXT("CP_Lobby") };
	for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
	{
		// "Play from here" in the editor spawns this class; it always wins when nothing was requested.
		if (Tag.IsNone() && It->GetClass()->GetName() == TEXT("PlayerStartPIE"))
		{
			return *It;
		}
		if (!Tag.IsNone() && It->PlayerStartTag == Tag)
		{
			return *It;
		}
		for (const FName& Default : Defaults)
		{
			if (It->PlayerStartTag == Default) { MapDefault = *It; }
		}
	}
	if (!Tag.IsNone() && !IsMenuMap())
	{
		UE_LOG(LogBlindSpot, Warning, TEXT("No player start tagged '%s' in this map."), *Tag.ToString());
	}
	return MapDefault ? MapDefault : Super::ChoosePlayerStart_Implementation(Player);
}

void ABSGameMode::StartPlay()
{
	UBSUISubsystem* UI = GetGameInstance() ? GetGameInstance()->GetSubsystem<UBSUISubsystem>() : nullptr;
	// Before BeginPlay is dispatched, so a director that wants its own fade overrides this one.
	if (UI) { UI->FadeTo(0.f, 1.5f); }

	Super::StartPlay();

	if (IsMenuMap())
	{
		if (UI) { UI->OpenMainMenu(); }
		return;
	}

	ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Player)
	{
		UE_LOG(LogBlindSpot, Error, TEXT("The player character was not spawned."));
		return;
	}
	Player->OnPlayerDied.AddDynamic(this, &ABSGameMode::HandlePlayerDied);

	if (UBSGameInstance* GameInstance = GetGameInstance<UBSGameInstance>())
	{
		GameInstance->InitializePlayer(Player);
	}
	if (UBSSaveSubsystem* Saves = GetGameInstance()->GetSubsystem<UBSSaveSubsystem>())
	{
		Saves->ApplyPendingLoadToWorld(GetWorld());
	}
}

void ABSGameMode::HandlePlayerDied()
{
	GetWorldTimerManager().SetTimer(DeathTimer, this, &ABSGameMode::ShowDeathScreen, 2.6f, false);
}

void ABSGameMode::ShowDeathScreen()
{
	if (UBSUISubsystem* UI = GetGameInstance()->GetSubsystem<UBSUISubsystem>())
	{
		UI->ShowDeath();
	}
}

#include "Core/BSGameInstance.h"

#include "BlindSpot.h"
#include "Core/BSProjectSettings.h"
#include "Engine/DataTable.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Horror/BSRealityComponent.h"
#include "Inventory/BSInventoryComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Player/BSFlashlightComponent.h"
#include "Player/BSPlayerCharacter.h"
#include "Save/BSSaveSubsystem.h"
#include "Story/BSObjectiveSubsystem.h"
#include "UI/BSUISubsystem.h"
#include "UObject/UObjectGlobals.h"

namespace BSTravel
{
	const FName FirstMap(TEXT("L_Forest"));
	const FName FirstCheckpoint(TEXT("CP_Road"));
	const FName MenuMap(TEXT("L_MainMenu"));
	const FName FlashlightItem(TEXT("Flashlight"));
	const FName TravelLock(TEXT("Travel"));
	constexpr float FadeOutSeconds = 0.7f;
}

void UBSGameInstance::Init()
{
	Super::Init();
	PreloadTables();
	FCoreUObjectDelegates::PostLoadMapWithWorld.AddUObject(this, &UBSGameInstance::HandleMapLoaded);
	if (GEngine)
	{
		GEngine->OnTravelFailure().AddUObject(this, &UBSGameInstance::HandleTravelFailure);
	}
}

void UBSGameInstance::Shutdown()
{
	FTSTicker::GetCoreTicker().RemoveTicker(TravelTicker);
	TravelTicker.Reset();
	FCoreUObjectDelegates::PostLoadMapWithWorld.RemoveAll(this);
	if (GEngine)
	{
		GEngine->OnTravelFailure().RemoveAll(this);
	}
	Super::Shutdown();
}

void UBSGameInstance::PreloadTables()
{
	const UBSProjectSettings* Settings = UBSProjectSettings::Get();
	for (const TSoftObjectPtr<UDataTable>& Soft : { Settings->ItemTable, Settings->DocumentTable, Settings->AudioCueTable,
		Settings->HorrorEventTable, Settings->ObjectiveTable })
	{
		if (UDataTable* Table = Soft.LoadSynchronous())
		{
			LoadedTables.Add(Table);
		}
		else
		{
			UE_LOG(LogBlindSpot, Warning, TEXT("Data table '%s' is missing. Run the editor content builder."), *Soft.ToString());
		}
	}
}

void UBSGameInstance::StartNewGame()
{
	if (bTravelling) { return; }
	TravelState = FBSTravelState();
	if (UBSSaveSubsystem* Saves = GetSubsystem<UBSSaveSubsystem>())
	{
		Saves->BeginNewGame();
	}
	if (UBSObjectiveSubsystem* Objectives = GetSubsystem<UBSObjectiveSubsystem>())
	{
		Objectives->ResetAll();
	}
	BeginTravel(BSTravel::FirstMap, BSTravel::FirstCheckpoint);
}

void UBSGameInstance::ContinueGame()
{
	if (bTravelling) { return; }
	UBSSaveSubsystem* Saves = GetSubsystem<UBSSaveSubsystem>();
	if (Saves && Saves->HasAnySave() && Saves->LoadSlot(Saves->GetLatestSlot()))
	{
		return;
	}
	UE_LOG(LogBlindSpot, Warning, TEXT("ContinueGame: no usable save, starting a new game."));
	StartNewGame();
}

void UBSGameInstance::TravelToMap(FName Map, FName StartTag)
{
	if (bTravelling) { return; }
	CapturePlayer();
	BeginTravel(Map, StartTag);
}

void UBSGameInstance::ReturnToMainMenu()
{
	if (bTravelling) { return; }
	TravelState = FBSTravelState();
	BeginTravel(BSTravel::MenuMap, NAME_None);
}

void UBSGameInstance::BeginTravel(FName Map, FName StartTag)
{
	const FString Path = UBSProjectSettings::GetMapPath(Map);
	if (Path.IsEmpty() || !FPackageName::DoesPackageExist(Path))
	{
		UE_LOG(LogBlindSpot, Error, TEXT("Cannot travel to '%s' (%s): the map does not exist."), *Map.ToString(), *Path);
		return;
	}

	bTravelling = true;
	TravelPath = Path;
	PendingStartTag = StartTag;

	if (ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
	{
		Player->SetInputLocked(true, BSTravel::TravelLock);
	}
	if (UBSUISubsystem* UI = GetSubsystem<UBSUISubsystem>())
	{
		UI->FadeTo(1.f, BSTravel::FadeOutSeconds);
	}
	// The core ticker also runs while the game is paused, so travelling from the pause menu works.
	TravelTicker = FTSTicker::GetCoreTicker().AddTicker(
		FTickerDelegate::CreateUObject(this, &UBSGameInstance::FinishTravel), BSTravel::FadeOutSeconds + 0.05f);
}

bool UBSGameInstance::FinishTravel(float)
{
	TravelTicker.Reset();
	UGameplayStatics::OpenLevel(this, FName(*TravelPath), true);
	return false;
}

void UBSGameInstance::HandleMapLoaded(UWorld* World)
{
	if (World && World->GetGameInstance() == this)
	{
		bTravelling = false;
	}
}

void UBSGameInstance::HandleTravelFailure(UWorld*, ETravelFailure::Type Type, const FString& Reason)
{
	if (!bTravelling) { return; }
	UE_LOG(LogBlindSpot, Error, TEXT("Travel to %s failed (%s): %s"), *TravelPath, ETravelFailure::ToString(Type), *Reason);
	bTravelling = false;
	if (ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
	{
		Player->SetInputLocked(false, BSTravel::TravelLock);
	}
	if (UBSUISubsystem* UI = GetSubsystem<UBSUISubsystem>())
	{
		UI->FadeTo(0.f, BSTravel::FadeOutSeconds);
	}
}

void UBSGameInstance::CapturePlayer()
{
	TravelState = FBSTravelState();
	const ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	// A dead player's state must not follow into the next map.
	if (!Player || Player->GetHealth() <= 0.f) { return; }
	TravelState.bValid = true;
	TravelState.Items = Player->GetInventory()->GetEntries();
	TravelState.Health = Player->GetHealth();
	TravelState.Stability = Player->GetReality()->GetStability();
	TravelState.Battery = Player->GetFlashlight()->GetBattery01();
	TravelState.bFlashlightOwned = Player->GetFlashlight()->IsOwned();
	TravelState.bFlashlightOn = Player->GetFlashlight()->IsOn();
}

void UBSGameInstance::InitializePlayer(ABSPlayerCharacter* Player)
{
	if (!Player) { return; }
	const FBSTravelState Carried = TravelState;
	TravelState = FBSTravelState();
	const UBSSaveSubsystem* Saves = GetSubsystem<UBSSaveSubsystem>();
	if (Saves && Saves->HasPendingLoad()) { return; }

	if (Carried.bValid)
	{
		UBSFlashlightComponent* Flashlight = Player->GetFlashlight();
		Player->GetInventory()->SetEntries(Carried.Items);
		Player->RestoreHealth(Carried.Health);
		Player->GetReality()->SetStability(Carried.Stability);
		Flashlight->SetOwned(Carried.bFlashlightOwned);
		Flashlight->SetBattery01(Carried.Battery);
		Flashlight->SetOn(Carried.bFlashlightOn);
		return;
	}

	TArray<FBSInventoryEntry> Items;
	const auto Give = [&Items](FName ItemId, int32 Count)
	{
		FBSInventoryEntry& Entry = Items.AddDefaulted_GetRef();
		Entry.ItemId = ItemId;
		Entry.Count = Count;
	};
	// In the story the flashlight comes out of the car trunk; a map opened on its own past that point needs one.
	if (UGameplayStatics::GetCurrentLevelName(Player, true) != BSTravel::FirstMap.ToString()) { Give(BSTravel::FlashlightItem, 1); }
	for (const TPair<FName, int32>& Pair : UBSProjectSettings::Get()->StartingItems) { Give(Pair.Key, Pair.Value); }
	// UBSFlashlightComponent becomes owned through the inventory change notification.
	Player->GetInventory()->SetEntries(Items);
}

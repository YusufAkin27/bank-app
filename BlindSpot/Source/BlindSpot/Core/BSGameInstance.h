#pragma once

#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Engine/EngineBaseTypes.h"
#include "Engine/GameInstance.h"
#include "Inventory/BSInventoryComponent.h"
#include "BSGameInstance.generated.h"

class ABSPlayerCharacter;
class UDataTable;

/** What the player carries from one map to the next when no save is being loaded. */
USTRUCT()
struct FBSTravelState
{
	GENERATED_BODY()
	UPROPERTY() bool bValid = false;
	UPROPERTY() TArray<FBSInventoryEntry> Items;
	UPROPERTY() float Health = 100.f;
	UPROPERTY() float Stability = 100.f;
	UPROPERTY() float Battery = 1.f;
	UPROPERTY() bool bFlashlightOwned = false;
	UPROPERTY() bool bFlashlightOn = false;
};

UCLASS()
class BLINDSPOT_API UBSGameInstance : public UGameInstance
{
	GENERATED_BODY()
public:
	virtual void Init() override;
	virtual void Shutdown() override;

	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void StartNewGame();
	/** Loads the newest save; starts a new game when there is none. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void ContinueGame();
	/** Fades out and opens the map. Inventory, health and flashlight come along; a pending save load overrides them. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void TravelToMap(FName Map, FName StartTag);
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void ReturnToMainMenu();
	UFUNCTION(BlueprintPure, Category = "BlindSpot") bool IsTravelling() const { return bTravelling; }

	/** Called by the game mode once every actor of the new map has begun play, before a pending load is applied. */
	void InitializePlayer(ABSPlayerCharacter* Player);

	/** Tag of the APlayerStart to use. None = the map's own default. */
	UPROPERTY(BlueprintReadOnly, Category = "BlindSpot") FName PendingStartTag;

private:
	void CapturePlayer();
	void BeginTravel(FName Map, FName StartTag);
	bool FinishTravel(float DeltaTime);
	void HandleMapLoaded(UWorld* World);
	void HandleTravelFailure(UWorld* World, ETravelFailure::Type Type, const FString& Reason);
	void PreloadTables();

	/** Holds the data tables: soft pointers alone would let them be collected between lookups. */
	UPROPERTY(Transient) TArray<TObjectPtr<UDataTable>> LoadedTables;
	UPROPERTY(Transient) FBSTravelState TravelState;

	FTSTicker::FDelegateHandle TravelTicker;
	FString TravelPath;
	bool bTravelling = false;
};

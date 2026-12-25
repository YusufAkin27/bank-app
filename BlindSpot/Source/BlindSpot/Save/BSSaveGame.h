#pragma once

#include "CoreMinimal.h"
#include "Core/BSTypes.h"
#include "GameFramework/SaveGame.h"
#include "Inventory/BSInventoryComponent.h"
#include "BSSaveGame.generated.h"

/** Everything that belongs to one map. Kept for every visited map. */
USTRUCT()
struct FBSMapState
{
	GENERATED_BODY()
	/** IBSSaveable::GetSaveId -> state: doors, drawers, pickups, props, puzzles, breakables. */
	UPROPERTY(SaveGame) TMap<FName, FBSActorState> Actors;
	UPROPERTY(SaveGame) TMap<FName, bool> Circuits;
	UPROPERTY(SaveGame) TMap<FName, bool> Variants;
};

UCLASS()
class BLINDSPOT_API UBSSaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	/** BSLogic::CurrentSaveVersion when written. */
	UPROPERTY(SaveGame) int32 Version = 0;

	// Slot screen.
	UPROPERTY(SaveGame) FDateTime SavedAt;
	UPROPERTY(SaveGame) float PlaySeconds = 0.f;
	UPROPERTY(SaveGame) int32 Chapter = 1;
	UPROPERTY(SaveGame) FName Checkpoint;

	// Player.
	UPROPERTY(SaveGame) FName Map;
	UPROPERTY(SaveGame) bool bHasTransform = false;
	UPROPERTY(SaveGame) FTransform PlayerTransform;
	UPROPERTY(SaveGame) FRotator ViewRotation = FRotator::ZeroRotator;
	UPROPERTY(SaveGame) TArray<FBSInventoryEntry> Inventory;
	UPROPERTY(SaveGame) float Health = 100.f;
	UPROPERTY(SaveGame) bool bFlashlightOwned = false;
	UPROPERTY(SaveGame) bool bFlashlightOn = false;
	UPROPERTY(SaveGame) float FlashlightBattery = 1.f;
	UPROPERTY(SaveGame) float Stability = 100.f;

	// World.
	UPROPERTY(SaveGame) TMap<FName, FBSMapState> Maps;
	UPROPERTY(SaveGame) TMap<FName, int32> HorrorHistory;

	// Story: written and read only by UBSObjectiveSubsystem::CaptureTo / RestoreFrom.
	UPROPERTY(SaveGame) TMap<FName, int32> StoryFlags;
	UPROPERTY(SaveGame) FName CurrentObjective;
	UPROPERTY(SaveGame) TArray<FName> CompletedObjectives;
	UPROPERTY(SaveGame) TArray<FName> ReadDocuments;
};

/** Progress that outlives every slot. */
UCLASS()
class BLINDSPOT_API UBSProfileSave : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY(SaveGame) TArray<int32> UnlockedChapters = { 1 };
	UPROPERTY(SaveGame) TArray<FName> SeenDocuments;
	UPROPERTY(SaveGame) TArray<EBSEnding> SeenEndings;
	UPROPERTY(SaveGame) bool bDemoCompleted = false;
};

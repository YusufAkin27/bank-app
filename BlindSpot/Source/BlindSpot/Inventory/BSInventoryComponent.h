#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/BSTypes.h"
#include "BSInventoryComponent.generated.h"

USTRUCT(BlueprintType)
struct FBSInventoryEntry
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, SaveGame, Category = "Inventory") FName ItemId;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, SaveGame, Category = "Inventory") int32 Count = 0;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FBSInventoryChanged);

/** Items the player carries, one entry per id, in pickup order. */
UCLASS(ClassGroup = (BlindSpot), meta = (BlueprintSpawnableComponent))
class BLINDSPOT_API UBSInventoryComponent : public UActorComponent
{
	GENERATED_BODY()
public:
	UBSInventoryComponent();

	/** Adds all of Count or nothing; false when the stack limit would be exceeded. */
	UFUNCTION(BlueprintCallable, Category = "Inventory") bool AddItem(FName ItemId, int32 Count = 1);
	/** Removes all of Count or nothing. */
	UFUNCTION(BlueprintCallable, Category = "Inventory") bool RemoveItem(FName ItemId, int32 Count = 1);
	UFUNCTION(BlueprintPure, Category = "Inventory") int32 GetCount(FName ItemId) const;
	UFUNCTION(BlueprintPure, Category = "Inventory") bool HasItem(FName ItemId) const;
	const TArray<FBSInventoryEntry>& GetEntries() const { return Entries; }
	void SetEntries(const TArray<FBSInventoryEntry>& NewEntries);

	/** Row of DT_Items; null for an unknown id. Do not keep the pointer. */
	static const FBSItemRow* FindItem(FName ItemId);

	UPROPERTY(BlueprintAssignable, Category = "Inventory") FBSInventoryChanged OnInventoryChanged;

private:
	static int32 GetMaxStack(FName ItemId);

	UPROPERTY(VisibleInstanceOnly, Category = "Inventory") TArray<FBSInventoryEntry> Entries;
};

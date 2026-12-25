#include "Inventory/BSInventoryComponent.h"

#include "BlindSpot.h"
#include "Core/BSProjectSettings.h"
#include "Engine/DataTable.h"

UBSInventoryComponent::UBSInventoryComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

const FBSItemRow* UBSInventoryComponent::FindItem(FName ItemId)
{
	if (ItemId.IsNone()) { return nullptr; }
	// UBSGameInstance keeps the table loaded, so this only resolves the pointer.
	const UDataTable* Table = UBSProjectSettings::Get()->ItemTable.LoadSynchronous();
	return Table ? Table->FindRow<FBSItemRow>(ItemId, TEXT("UBSInventoryComponent::FindItem"), false) : nullptr;
}

int32 UBSInventoryComponent::GetMaxStack(FName ItemId)
{
	if (const FBSItemRow* Row = FindItem(ItemId)) { return FMath::Max(1, Row->MaxStack); }

	static TSet<FName> Reported;
	if (!Reported.Contains(ItemId))
	{
		Reported.Add(ItemId);
		UE_LOG(LogBlindSpot, Warning, TEXT("Item '%s' has no row in DT_Items."), *ItemId.ToString());
	}
	return 99;
}

bool UBSInventoryComponent::AddItem(FName ItemId, int32 Count)
{
	if (ItemId.IsNone() || Count <= 0) { return false; }

	FBSInventoryEntry* Entry = Entries.FindByPredicate([ItemId](const FBSInventoryEntry& E) { return E.ItemId == ItemId; });
	const int32 Current = Entry ? Entry->Count : 0;
	if (Count > GetMaxStack(ItemId) - Current) { return false; }

	if (!Entry)
	{
		Entry = &Entries.AddDefaulted_GetRef();
		Entry->ItemId = ItemId;
	}
	Entry->Count = Current + Count;
	OnInventoryChanged.Broadcast();
	return true;
}

bool UBSInventoryComponent::RemoveItem(FName ItemId, int32 Count)
{
	if (Count <= 0) { return false; }
	const int32 Index = Entries.IndexOfByPredicate([ItemId](const FBSInventoryEntry& E) { return E.ItemId == ItemId; });
	if (Index == INDEX_NONE || Entries[Index].Count < Count) { return false; }

	Entries[Index].Count -= Count;
	if (Entries[Index].Count == 0) { Entries.RemoveAt(Index); }
	OnInventoryChanged.Broadcast();
	return true;
}

int32 UBSInventoryComponent::GetCount(FName ItemId) const
{
	const FBSInventoryEntry* Entry = Entries.FindByPredicate([ItemId](const FBSInventoryEntry& E) { return E.ItemId == ItemId; });
	return Entry ? Entry->Count : 0;
}

bool UBSInventoryComponent::HasItem(FName ItemId) const
{
	return GetCount(ItemId) > 0;
}

void UBSInventoryComponent::SetEntries(const TArray<FBSInventoryEntry>& NewEntries)
{
	Entries.Reset(NewEntries.Num());
	for (const FBSInventoryEntry& Entry : NewEntries)
	{
		if (Entry.ItemId.IsNone() || Entry.Count <= 0) { continue; }
		if (FBSInventoryEntry* Known = Entries.FindByPredicate([&Entry](const FBSInventoryEntry& E) { return E.ItemId == Entry.ItemId; }))
		{
			Known->Count += Entry.Count;
		}
		else
		{
			Entries.Add(Entry);
		}
	}
	OnInventoryChanged.Broadcast();
}

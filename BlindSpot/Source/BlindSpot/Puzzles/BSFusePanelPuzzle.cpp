#include "Puzzles/BSFusePanelPuzzle.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Environment/BSPowerSubsystem.h"
#include "Interaction/BSPickupActor.h"
#include "Interaction/BSWorldHelpers.h"
#include "Inventory/BSInventoryComponent.h"
#include "Player/BSPlayerCharacter.h"
#include "Puzzles/BSPuzzleText.h"
#include "UI/BSLocalization.h"

namespace
{
	const FName FuseSlotPart(TEXT("Fuse"));
	const FName FuseMainPart(TEXT("Main"));
}

ABSFusePanelPuzzle::ABSFusePanelPuzzle() { HintKey = TEXT("Puz_HintFuse"); }

int32 ABSFusePanelPuzzle::RatingOf(FName ItemId)
{
	int32 Rating = 0;
	for (const TCHAR C : ItemId.ToString()) { if (FChar::IsDigit(C)) { Rating = Rating * 10 + FChar::ConvertCharDigitToInt(C); } }
	return Rating;
}

FName ABSFusePanelPuzzle::ItemOf(int32 Rating) { return FName(*FString::Printf(TEXT("Fuse%dA"), Rating)); }

bool ABSFusePanelPuzzle::HasSupply() const
{
	const UBSPowerSubsystem* Power = Circuit.IsNone() ? nullptr : BSWorld::WorldSubsystem<UBSPowerSubsystem>(this);
	return Power ? Power->IsCircuitPowered(Circuit) : IsSolved();
}

void ABSFusePanelPuzzle::PowerCircuit() const
{
	if (UBSPowerSubsystem* Power = Circuit.IsNone() ? nullptr : BSWorld::WorldSubsystem<UBSPowerSubsystem>(this)) { Power->SetCircuitPowered(Circuit, true); }
}

void ABSFusePanelPuzzle::BeginPlay()
{
	Super::BeginPlay();
	if (UBSPowerSubsystem* Power = BSWorld::WorldSubsystem<UBSPowerSubsystem>(this)) { Power->OnCircuitChanged.AddUniqueDynamic(this, &ABSFusePanelPuzzle::HandleCircuitChanged); }
}

void ABSFusePanelPuzzle::BuildPuzzle()
{
	if (RequiredFuses.IsEmpty()) { RequiredFuses.Add(TEXT("Fuse10A")); }
	std::vector<int> Ratings;
	for (const FName& Item : RequiredFuses) { Ratings.push_back(FMath::Max(1, RatingOf(Item))); }
	Model = BSLogic::FusePanelModel(Ratings);

	const int32 Count = RequiredFuses.Num();
	for (int32 I = 0; I < Count; ++I)
	{
		const FBSItemRow* Row = UBSInventoryComponent::FindItem(ItemOf(Model.RequiredAt(I)));
		const FVector Offset = SocketOr(TEXT("Fuse"), I, FVector((I - (Count - 1) * 0.5) * 9.0, 9.0, 6.0));
		AddPart(FuseSlotPart, I, Offset, FVector(4.0, 4.0, 6.0), Row ? Row->Mesh : TSoftObjectPtr<UStaticMesh>());
	}
	AddPart(FuseMainPart, 0, SocketOr(TEXT("Main"), 0, FVector(0.0, 10.0, -14.0)), FVector(6.0, 6.0, 7.0), LeverMesh, EBSInteractionType::Hold, 0.7f);
}

void ABSFusePanelPuzzle::RefreshVisuals()
{
	// Before the blackout the original fuses are in place; it burns them.
	const bool bOriginal = !IsSolved() && HasSupply();
	for (const FBSPuzzlePart& Part : Parts)
	{
		if (!Part.Visual) { continue; }
		if (Part.Id == FuseMainPart)
		{
			Part.Visual->SetRelativeRotation(FRotator(0.0, 0.0, bOriginal || Model.IsEnergised() ? LeverOnRoll : LeverOffRoll));
			continue;
		}
		const int32 Rating = bOriginal ? Model.RequiredAt(Part.Index) : Model.At(Part.Index);
		Part.Visual->SetVisibility(Rating > 0);
		if (const FBSItemRow* Row = Rating > 0 ? UBSInventoryComponent::FindItem(ItemOf(Rating)) : nullptr) { BSWorld::ApplyMesh(Part.Visual, Row->Mesh); }
	}
}

bool ABSFusePanelPuzzle::CanInteract_Implementation(APawn* InstigatorPawn) const
{
	return Super::CanInteract_Implementation(InstigatorPawn) && !HasSupply();
}

std::vector<int> ABSFusePanelPuzzle::HeldRatings(const UBSInventoryComponent& Inventory)
{
	std::vector<int> Held;
	for (const FBSInventoryEntry& Entry : Inventory.GetEntries())
	{
		const FBSItemRow* Row = UBSInventoryComponent::FindItem(Entry.ItemId);
		if (Row && Row->Category == EBSItemCategory::Fuse && Entry.Count > 0) { Held.push_back(RatingOf(Entry.ItemId)); }
	}
	return Held;
}

FText ABSFusePanelPuzzle::GetPartText(const FBSPuzzlePart& Part, const APawn* InstigatorPawn) const
{
	if (Part.Id == FuseMainPart) { return BSLoc::Text(TEXT("Puz_FuseMain")); }
	const int32 Rating = Model.At(Part.Index);
	const ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(InstigatorPawn);
	const int32 Next = Player && Player->GetInventory() ? BSLogic::FusePanelModel::NextRating(Rating, HeldRatings(*Player->GetInventory())) : 0;
	if (Next > 0) { return BSLoc::Format(TEXT("Puz_FuseInsert"), { FText::AsNumber(Next) }); }
	return Rating > 0 ? BSLoc::Format(TEXT("Puz_FuseRemove"), { FText::AsNumber(Rating) }) : BSLoc::Text(TEXT("Puz_FuseEmpty"));
}

void ABSFusePanelPuzzle::OnPartUsed(const FBSPuzzlePart& Part, APawn* InstigatorPawn)
{
	if (Part.Id == FuseMainPart)
	{
		ThrowLever();
		return;
	}
	const ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(InstigatorPawn);
	if (UBSInventoryComponent* Inventory = Player ? Player->GetInventory() : nullptr) { UseSlot(Part.Index, *Inventory); }
}

void ABSFusePanelPuzzle::UseSlot(int32 Slot, UBSInventoryComponent& Inventory)
{
	const int32 Current = Model.At(Slot);
	const int32 Next = BSLogic::FusePanelModel::NextRating(Current, HeldRatings(Inventory));
	if (Next == 0 && Current == 0)
	{
		if (!TryTakeSpare(Model.RequiredAt(Slot), Inventory)) { Say(TEXT("Puz_FuseNone")); }
		return;
	}

	if (Next > 0 && !Inventory.RemoveItem(ItemOf(Next))) { return; }
	const int32 Previous = Model.Exchange(Slot, Next);
	if (Previous > 0 && !Inventory.AddItem(ItemOf(Previous)))
	{
		// The bag has no room for it: leave everything as it was.
		Model.Exchange(Slot, Previous);
		if (Next > 0) { Inventory.AddItem(ItemOf(Next)); }
		Say(TEXT("Msg_InventoryFull"));
		return;
	}
	PlayCue(TEXT("Fuse_Insert"));
	RefreshVisuals();
}

bool ABSFusePanelPuzzle::TryTakeSpare(int32 Rating, UBSInventoryComponent& Inventory)
{
	const FName Item = ItemOf(Rating);
	if (Model.Missing(Rating, Inventory.GetCount(Item)) == 0) { return false; }
	for (TActorIterator<ABSPickupActor> It(GetWorld()); It; ++It)
	{
		if (It->ItemId == Item && !It->IsHidden()) { return false; } // Still to be found.
	}
	if (!Inventory.AddItem(Item)) { return false; }
	PlayCue(TEXT("Pickup"));
	Say(TEXT("Puz_FuseSpare"), 4.f);
	return true;
}

void ABSFusePanelPuzzle::ThrowLever()
{
	using EResult = BSLogic::FusePanelModel::Result;
	switch (Model.ThrowMain())
	{
	case EResult::Incomplete:
		PlayCue(TEXT("Handle_Rattle"), 0.15f);
		Say(TEXT("Puz_FuseGap"));
		break;
	case EResult::Tripped:
		PlayCue(TEXT("Power_Down"), 0.6f);
		Say(TEXT("Puz_FuseTripped"));
		ReportFailure();
		break;
	case EResult::Energised:
		PlayCue(TEXT("Power_Up"), 0.5f);
		RefreshVisuals();
		Solve(); // First: listeners of the circuit may ask whether the panel is solved.
		PowerCircuit();
		break;
	}
}

void ABSFusePanelPuzzle::OnPuzzleSolved(bool bRestored)
{
	if (bRestored || Model.IsEnergised()) { return; } // A save restores fuses and circuits itself.
	// Solved from outside, not by the lever.
	for (int32 I = 0; I < Model.Num(); ++I) { Model.Exchange(I, Model.RequiredAt(I)); }
	Model.ThrowMain();
	PowerCircuit();
	RefreshVisuals();
}

void ABSFusePanelPuzzle::HandleCircuitChanged(FName ChangedCircuit, bool bPowered)
{
	if (ChangedCircuit != Circuit) { return; }
	if (!bPowered) { Model.SwitchOff(); }
	RefreshVisuals();
}

FString ABSFusePanelPuzzle::SaveModel() const { return BSPuzzle::ToFString(Model.Serialize()); }
void ABSFusePanelPuzzle::LoadModel(const FString& Text) { Model.Restore(BSPuzzle::ToStd(Text)); }

#include "Environment/BSVariantSubsystem.h"

#include "Audio/BSAudioSubsystem.h"
#include "BlindSpot.h"
#include "CollisionQueryParams.h"
#include "Components/LightComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Engine/Light.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Environment/BSAreaVolume.h"
#include "Interaction/BSWorldHelpers.h"
#include "Player/BSPlayerCharacter.h"

bool UBSVariantSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

bool UBSVariantSubsystem::ParseTag(FName Tag, FName& OutVariant)
{
	FString Text = Tag.ToString();
	if (!Text.RemoveFromStart(TEXT("Variant.")) && !Text.RemoveFromStart(TEXT("Variant:"))) { return false; }
	OutVariant = FName(*Text);
	return !OutVariant.IsNone();
}

void UBSVariantSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	for (TActorIterator<AActor> It(&InWorld); It; ++It)
	{
		for (const FName& Tag : It->Tags)
		{
			FName Variant;
			if (!ParseTag(Tag, Variant)) { continue; }
			FMember& Member = Variants.FindOrAdd(Variant).Members.AddDefaulted_GetRef();
			Member.Actor = *It;
			break;
		}
	}
	for (TPair<FName, FVariantState>& Pair : Variants)
	{
		if (!Pair.Key.ToString().EndsWith(TEXT("_Before"))) { SetVariantActive(Pair.Key, false); }
	}
}

bool UBSVariantSubsystem::IsVariantActive(FName Variant) const
{
	const FVariantState* Found = Variants.Find(Variant);
	return Found && Found->bActive;
}

void UBSVariantSubsystem::SetVariantActive(FName Variant, bool bActive)
{
	FVariantState* Found = Variants.Find(Variant);
	if (!Found)
	{
		UE_LOG(LogBlindSpot, Verbose, TEXT("Variant %s has no members in this map."), *Variant.ToString());
		return;
	}
	if (Found->bActive == bActive) { return; }
	Found->bActive = bActive;
	for (FMember& Member : Found->Members) { ApplyMember(Member, bActive); }
	OnVariantChanged.Broadcast(Variant, bActive);
}

void UBSVariantSubsystem::ApplyMember(FMember& Member, bool bActive) const
{
	AActor* Actor = Member.Actor.Get();
	if (!Actor) { return; }
	UPrimitiveComponent* Root = Cast<UPrimitiveComponent>(Actor->GetRootComponent());
	if (bActive)
	{
		Actor->SetActorHiddenInGame(Member.bWasHidden);
		// Collected pickups refuse to reappear and must stay untouchable as well.
		Actor->SetActorEnableCollision(!Actor->IsHidden());
		if (Member.bWasSimulating && Root) { Root->SetSimulatePhysics(true); }
	}
	else
	{
		Member.bWasHidden = Actor->IsHidden();
		Member.bWasSimulating = Root && Root->IsSimulatingPhysics();
		// Without collision a simulated body would fall out of the world.
		if (Member.bWasSimulating) { Root->SetSimulatePhysics(false); }
		Actor->SetActorHiddenInGame(true);
		Actor->SetActorEnableCollision(false);
	}
	if (const ALight* Light = Cast<ALight>(Actor)) { Light->GetLightComponent()->SetVisibility(bActive && !Member.bWasHidden); }
}

bool UBSVariantSubsystem::IsVariantSafeToSwap(FName Variant) const
{
	const FVariantState* Found = Variants.Find(Variant);
	FVector ViewLocation;
	FRotator ViewRotation;
	if (!Found || !BSWorld::GetPlayerView(this, ViewLocation, ViewRotation)) { return true; }
	const ABSPlayerCharacter* Player = BSWorld::GetPlayer(this);
	const FVector ViewDirection = ViewRotation.Vector();

	for (const FMember& Member : Found->Members)
	{
		const AActor* Actor = Member.Actor.Get();
		if (!Actor) { continue; }
		// Hidden actors have no registered bounds in some paths, so components are asked directly.
		FBox Box = Actor->GetComponentsBoundingBox(true);
		if (!Box.IsValid) { Box = FBox::BuildAABB(Actor->GetActorLocation(), FVector(40.0)); }
		if (Box.ExpandBy(60.0).IsInsideOrOn(ViewLocation) || (Player && Box.ExpandBy(40.0).IsInsideOrOn(Player->GetActorLocation()))) { return false; }
		// The renderer already knows that a visible member was occluded; hidden ones need the traces.
		if (Found->bActive && !Actor->WasRecentlyRendered(0.25f)) { continue; }
		if (IsPlaceVisible(*Actor, Box, ViewLocation, ViewDirection)) { return false; }
	}
	return true;
}

bool UBSVariantSubsystem::IsPlaceVisible(const AActor& Actor, const FBox& Box, const FVector& ViewLocation, const FVector& ViewDirection) const
{
	// Cone around the widest field of view plus a margin for quick turns.
	const double ConeCosine = FMath::Cos(FMath::DegreesToRadians(62.0));
	FCollisionQueryParams Params(SCENE_QUERY_STAT(BSVariantSight), false, &Actor);
	if (const ABSPlayerCharacter* Player = BSWorld::GetPlayer(this)) { Params.AddIgnoredActor(Player); }

	const FVector Center = Box.GetCenter();
	const FVector Extent = Box.GetExtent();
	for (int32 X = -1; X <= 1; ++X)
	{
		for (int32 Y = -1; Y <= 1; ++Y)
		{
			for (int32 Z = -1; Z <= 1; ++Z)
			{
				const FVector Point = Center + Extent * FVector(X, Y, Z) * 0.92;
				const FVector Offset = Point - ViewLocation;
				if (FVector::DotProduct(Offset.GetSafeNormal(), ViewDirection) < ConeCosine) { continue; }
				if (!GetWorld()->LineTraceTestByChannel(ViewLocation, Point, ECC_Visibility, Params)) { return true; }
			}
		}
	}
	return false;
}

ABSAreaVolume* UBSVariantSubsystem::GetPlayerAreaVolume() const
{
	ABSAreaVolume* Best = nullptr;
	double BestVolume = TNumericLimits<double>::Max();
	for (const TWeakObjectPtr<ABSAreaVolume>& Entry : Entered)
	{
		ABSAreaVolume* Volume = Entry.Get();
		if (Volume && Volume->GetSize() < BestVolume)
		{
			Best = Volume;
			BestVolume = Volume->GetSize();
		}
	}
	return Best;
}

void UBSVariantSubsystem::NotifyArea(ABSAreaVolume* Volume, bool bEntered)
{
	Entered.RemoveAll([Volume](const TWeakObjectPtr<ABSAreaVolume>& Entry) { return !Entry.IsValid() || Entry.Get() == Volume; });
	if (bEntered && Volume) { Entered.Add(Volume); }
	RefreshArea();
}

void UBSVariantSubsystem::RefreshArea()
{
	const ABSAreaVolume* Volume = GetPlayerAreaVolume();
	// Crossing the gap between two volumes keeps the last area.
	if (!Volume || Volume->AreaId == PlayerArea) { return; }
	const FName Old = PlayerArea;
	PlayerArea = Volume->AreaId;
	if (UBSAudioSubsystem* Audio = BSWorld::GameSubsystem<UBSAudioSubsystem>(this)) { Audio->SetAmbience(PlayerArea); }
	OnPlayerAreaChanged.Broadcast(Old, PlayerArea);
}

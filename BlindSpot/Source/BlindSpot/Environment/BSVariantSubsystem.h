#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "BSVariantSubsystem.generated.h"

class ABSAreaVolume;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FBSPlayerAreaChanged, FName, OldArea, FName, NewArea);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FBSVariantChanged, FName, Variant, bool, bActive);

/**
 * Parts of the map that can be exchanged while nobody looks. Members carry the actor tag "Variant.<Name>" (or
 * "Variant:<Name>"). At level start only variants whose name ends in "_Before" are active.
 * Also knows which area the player is in.
 */
UCLASS()
class BLINDSPOT_API UBSVariantSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Variant") void SetVariantActive(FName Variant, bool bActive);
	/** A variant without members counts as inactive. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Variant") bool IsVariantActive(FName Variant) const;
	/** The player neither sees any member's place nor stands in it. Ask for both variants of a swap. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Variant") bool IsVariantSafeToSwap(FName Variant) const;
	/** None until the first area is entered; kept in the gaps between areas. In nested volumes the smallest wins. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Variant") FName GetPlayerArea() const { return PlayerArea; }
	/** Volume of the player's area, null outside. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Variant") ABSAreaVolume* GetPlayerAreaVolume() const;

	UPROPERTY(BlueprintAssignable, Category = "BlindSpot|Variant") FBSPlayerAreaChanged OnPlayerAreaChanged;
	UPROPERTY(BlueprintAssignable, Category = "BlindSpot|Variant") FBSVariantChanged OnVariantChanged;

	/** Called by the volumes. */
	void NotifyArea(ABSAreaVolume* Volume, bool bEntered);

	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	struct FMember
	{
		TWeakObjectPtr<AActor> Actor;
		/** State before the variant was switched off. */
		bool bWasHidden = false;
		bool bWasSimulating = false;
	};
	struct FVariantState
	{
		TArray<FMember> Members;
		bool bActive = true;
	};

	static bool ParseTag(FName Tag, FName& OutVariant);
	void ApplyMember(FMember& Member, bool bActive) const;
	bool IsPlaceVisible(const AActor& Actor, const FBox& Box, const FVector& ViewLocation, const FVector& ViewDirection) const;
	void RefreshArea();

	TMap<FName, FVariantState> Variants;
	TArray<TWeakObjectPtr<ABSAreaVolume>> Entered;
	FName PlayerArea;
};

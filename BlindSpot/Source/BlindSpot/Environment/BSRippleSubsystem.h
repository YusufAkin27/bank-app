#pragma once

#include "CoreMinimal.h"
#include "Engine/TimerHandle.h"
#include "Subsystems/WorldSubsystem.h"
#include "BSRippleSubsystem.generated.h"

class UMaterialParameterCollection;

/**
 * Feeds the newest ripples to water materials through MPC_Weather: vectors Ripple_0..Ripple_7 =
 * (world X, world Y, start time in game seconds, strength 0..1). Also makes rings when the player walks through
 * puddles, i.e. over ground whose physical material is water.
 */
UCLASS()
class BLINDSPOT_API UBSRippleSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	static constexpr int32 RippleSlots = 8;

	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Water") void AddRipple(FVector Location, float Strength01);

	/** Shared collection; null when the asset does not exist. */
	UMaterialParameterCollection* GetCollection();
	void SetScalar(FName Parameter, float Value);
	void SetVector(FName Parameter, const FLinearColor& Value);

	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	void PollPlayer();

	UPROPERTY(Transient) TObjectPtr<UMaterialParameterCollection> Collection;
	FTimerHandle PollTimer;
	FVector LastStep = FVector::ZeroVector;
	int32 NextSlot = 0;
	bool bCollectionResolved = false;
};

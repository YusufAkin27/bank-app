#pragma once

#include "CoreMinimal.h"
#include "Core/Logic/PowerModel.h"
#include "Subsystems/WorldSubsystem.h"
#include "BSPowerSubsystem.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FBSCircuitChanged, FName, Circuit, bool, bPowered);

/**
 * Electrical supply of the map. A blackout cuts the supply at once and OnCircuitChanged fires immediately; each
 * consumer then keeps running for GetShutdownDelay, which makes the darkness travel away from its origin.
 */
UCLASS()
class BLINDSPOT_API UBSPowerSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Power") void SetCircuitPowered(FName Circuit, bool bPowered);
	/** An unknown circuit is powered. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Power") bool IsCircuitPowered(FName Circuit) const;
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Power") void BeginBlackout(FName Circuit, FVector Origin, float SecondsPerMeter);

	/** Wall switch: affects lamps only, not the supply. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Power") void SetCircuitSwitched(FName Circuit, bool bSwitchedOn);
	/** Supplied and switched on. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Power") bool IsCircuitLive(FName Circuit) const;
	/** Seconds until a running blackout reaches Location; 0 when it already has or none is running. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Power") float GetShutdownDelay(FName Circuit, FVector Location) const;

	/** Supply changes. */
	UPROPERTY(BlueprintAssignable, Category = "BlindSpot|Power") FBSCircuitChanged OnCircuitChanged;
	/** Supply or wall switch changes: what a lamp cares about. */
	UPROPERTY(BlueprintAssignable, Category = "BlindSpot|Power") FBSCircuitChanged OnCircuitLiveChanged;

private:
	double Now() const;

	BSLogic::TPowerModel<FName> Model;
};

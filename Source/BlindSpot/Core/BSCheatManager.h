#pragma once

#include "CoreMinimal.h"
#include "GameFramework/CheatManager.h"
#include "BSCheatManager.generated.h"

class ABSPlayerCharacter;

/** Development console commands. The engine does not create cheat managers in Shipping builds. */
UCLASS()
class BLINDSPOT_API UBSCheatManager : public UCheatManager
{
	GENERATED_BODY()
public:
	UFUNCTION(Exec) void BSHelp();
	UFUNCTION(Exec) void BSGive(FName ItemId, int32 Count = 1);
	UFUNCTION(Exec) void BSBattery(float Charge01);
	UFUNCTION(Exec) void BSMalfunction(float Seconds);
	UFUNCTION(Exec) void BSHurt(float Damage);
	UFUNCTION(Exec) void BSHealth(float Value);
	UFUNCTION(Exec) void BSReality(float Value);
	UFUNCTION(Exec) void BSTension(float Delta);
	UFUNCTION(Exec) void BSEvent(FName EventId);
	UFUNCTION(Exec) void BSFlag(FName Flag, int32 Value = 1);
	UFUNCTION(Exec) void BSObjective(FName ObjectiveId);
	UFUNCTION(Exec) void BSPower(FName Circuit, bool bOn);
	UFUNCTION(Exec) void BSLighting(FName State, float Seconds = 4.f);
	UFUNCTION(Exec) void BSVariant(FName Variant, bool bActive);
	UFUNCTION(Exec) void BSGoto(FName StartTag);
	UFUNCTION(Exec) void BSMap(FName Map, FName StartTag);
	UFUNCTION(Exec) void BSWater(float DepthCm);
	UFUNCTION(Exec) void BSStatus();

private:
	ABSPlayerCharacter* GetBSPlayer() const;
};

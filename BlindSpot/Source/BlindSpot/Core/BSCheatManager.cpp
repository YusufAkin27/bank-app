#include "Core/BSCheatManager.h"

#include "BlindSpot.h"
#include "Core/BSGameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Environment/BSLightingStateSubsystem.h"
#include "Environment/BSPowerSubsystem.h"
#include "Environment/BSVariantSubsystem.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "Horror/BSHorrorDirector.h"
#include "Horror/BSRealityComponent.h"
#include "Inventory/BSInventoryComponent.h"
#include "Player/BSFlashlightComponent.h"
#include "Player/BSPlayerCharacter.h"
#include "Player/BSStaminaComponent.h"
#include "Story/BSObjectiveSubsystem.h"

ABSPlayerCharacter* UBSCheatManager::GetBSPlayer() const
{
	const APlayerController* Controller = GetOuterAPlayerController();
	return Controller ? Cast<ABSPlayerCharacter>(Controller->GetPawn()) : nullptr;
}

void UBSCheatManager::BSHelp()
{
	UE_LOG(LogBlindSpot, Display, TEXT("BSGive Item [Count] | BSBattery 0..1 | BSMalfunction Sec | BSHurt Dmg | BSHealth V | BSReality V | "
		"BSTension Delta | BSEvent Id | BSFlag Flag [Value] | BSObjective Id | BSPower Circuit 0/1 | BSLighting Normal/PowerCut/Blackout/Lightning [Sec] | BSVariant Id 0/1 | BSGoto StartTag | "
		"BSMap Map StartTag | BSWater Cm | BSStatus | God"));
}

void UBSCheatManager::BSGive(FName ItemId, int32 Count)
{
	if (ABSPlayerCharacter* Player = GetBSPlayer())
	{
		const bool bAdded = Player->GetInventory()->AddItem(ItemId, FMath::Max(1, Count));
		UE_LOG(LogBlindSpot, Display, TEXT("BSGive %s: %s"), *ItemId.ToString(), bAdded ? TEXT("ok") : TEXT("no room"));
	}
}

void UBSCheatManager::BSBattery(float Charge01)
{
	if (ABSPlayerCharacter* Player = GetBSPlayer()) { Player->GetFlashlight()->SetBattery01(Charge01); }
}

void UBSCheatManager::BSMalfunction(float Seconds)
{
	if (ABSPlayerCharacter* Player = GetBSPlayer()) { Player->GetFlashlight()->TriggerMalfunction(Seconds); }
}

void UBSCheatManager::BSHurt(float Damage)
{
	if (ABSPlayerCharacter* Player = GetBSPlayer()) { Player->ApplyCreatureHit(Damage, nullptr); }
}

void UBSCheatManager::BSHealth(float Value)
{
	if (ABSPlayerCharacter* Player = GetBSPlayer()) { Player->RestoreHealth(Value); }
}

void UBSCheatManager::BSReality(float Value)
{
	if (ABSPlayerCharacter* Player = GetBSPlayer()) { Player->GetReality()->SetStability(Value); }
}

void UBSCheatManager::BSTension(float Delta)
{
	if (UBSHorrorDirector* Director = GetWorld()->GetSubsystem<UBSHorrorDirector>()) { Director->AddTension(Delta, TEXT("Cheat")); }
}

void UBSCheatManager::BSEvent(FName EventId)
{
	if (UBSHorrorDirector* Director = GetWorld()->GetSubsystem<UBSHorrorDirector>())
	{
		const bool bFired = Director->TryTriggerEvent(EventId, true);
		UE_LOG(LogBlindSpot, Display, TEXT("BSEvent %s: %s"), *EventId.ToString(), bFired ? TEXT("fired") : TEXT("cannot run here"));
	}
}

void UBSCheatManager::BSFlag(FName Flag, int32 Value)
{
	if (UBSObjectiveSubsystem* Objectives = GetWorld()->GetGameInstance()->GetSubsystem<UBSObjectiveSubsystem>())
	{
		Objectives->SetFlag(Flag, Value);
	}
}

void UBSCheatManager::BSObjective(FName ObjectiveId)
{
	if (UBSObjectiveSubsystem* Objectives = GetWorld()->GetGameInstance()->GetSubsystem<UBSObjectiveSubsystem>())
	{
		Objectives->SetObjective(ObjectiveId);
	}
}

void UBSCheatManager::BSPower(FName Circuit, bool bOn)
{
	if (UBSPowerSubsystem* Power = GetWorld()->GetSubsystem<UBSPowerSubsystem>()) { Power->SetCircuitPowered(Circuit, bOn); }
}

void UBSCheatManager::BSLighting(FName State, float Seconds)
{
	if (UBSLightingStateSubsystem* Lighting = GetWorld()->GetSubsystem<UBSLightingStateSubsystem>()) { Lighting->SetLightingState(State, Seconds); }
}

void UBSCheatManager::BSVariant(FName Variant, bool bActive)
{
	if (UBSVariantSubsystem* Variants = GetWorld()->GetSubsystem<UBSVariantSubsystem>()) { Variants->SetVariantActive(Variant, bActive); }
}

void UBSCheatManager::BSGoto(FName StartTag)
{
	ABSPlayerCharacter* Player = GetBSPlayer();
	if (!Player) { return; }
	for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
	{
		if (It->PlayerStartTag == StartTag)
		{
			Player->TeleportTo(It->GetActorLocation(), It->GetActorRotation());
			if (AController* Controller = Player->GetController()) { Controller->SetControlRotation(It->GetActorRotation()); }
			return;
		}
	}
	UE_LOG(LogBlindSpot, Warning, TEXT("BSGoto: no player start '%s' in this map."), *StartTag.ToString());
}

void UBSCheatManager::BSMap(FName Map, FName StartTag)
{
	if (UBSGameInstance* GameInstance = GetWorld()->GetGameInstance<UBSGameInstance>()) { GameInstance->TravelToMap(Map, StartTag); }
}

void UBSCheatManager::BSWater(float DepthCm)
{
	if (ABSPlayerCharacter* Player = GetBSPlayer()) { Player->SetWaterDepth(DepthCm); }
}

void UBSCheatManager::BSStatus()
{
	const ABSPlayerCharacter* Player = GetBSPlayer();
	if (!Player) { return; }
	const UBSHorrorDirector* Director = GetWorld()->GetSubsystem<UBSHorrorDirector>();
	UE_LOG(LogBlindSpot, Display,
		TEXT("Health %.0f  Stamina %.2f  Battery %.2f  Reality %.0f  Tension %.0f  Dark %s (%.0fs)  LookBack %.0fs ago, %.1f/min  Run %.0f%%"),
		Player->GetHealth(), Player->GetStamina()->GetStamina01(), Player->GetFlashlight()->GetBattery01(),
		Player->GetReality()->GetStability(), Director ? Director->GetTension() : 0.f,
		Player->IsInDarkness() ? TEXT("yes") : TEXT("no"), Player->GetDarknessSeconds(),
		Player->GetSecondsSinceLookBack(), Player->GetLookBackRate(), Player->GetRunFraction() * 100.f);
}

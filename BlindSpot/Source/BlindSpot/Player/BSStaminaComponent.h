#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/Logic/StaminaModel.h"
#include "BSStaminaComponent.generated.h"

/** Advanced by the character after movement, so it never sees a stale running state. */
UCLASS(ClassGroup = (BlindSpot))
class BLINDSPOT_API UBSStaminaComponent : public UActorComponent
{
	GENERATED_BODY()
public:
	UBSStaminaComponent();

	void Advance(float DeltaTime, bool bRunning, bool bMoving, bool bCrouched);
	void Drain(float Amount);
	void ResetStamina();

	UFUNCTION(BlueprintPure, Category = "Stamina") float GetStamina01() const { return Model.GetStamina01(); }
	UFUNCTION(BlueprintPure, Category = "Stamina") bool IsExhausted() const { return Model.IsExhausted(); }
	UFUNCTION(BlueprintPure, Category = "Stamina") bool CanRun() const { return Model.CanRun(); }
	/** 0 calm .. 1 gasping; lags behind the stamina value. */
	UFUNCTION(BlueprintPure, Category = "Stamina") float GetBreathIntensity() const { return Model.GetBreathIntensity(); }
	float GetRunSpeedScale() const { return Model.GetRunSpeedScale(); }

private:
	BSLogic::StaminaModel Model;
};

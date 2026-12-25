#include "Player/BSStaminaComponent.h"

UBSStaminaComponent::UBSStaminaComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UBSStaminaComponent::Advance(float DeltaTime, bool bRunning, bool bMoving, bool bCrouched)
{
	Model.Tick(DeltaTime, bRunning, bMoving, bCrouched);
}

void UBSStaminaComponent::Drain(float Amount)
{
	Model.Drain(Amount);
}

void UBSStaminaComponent::ResetStamina()
{
	Model.Reset();
}

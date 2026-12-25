// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "GameFramework/Actor.h"
class UPawnMovementComponent; class APlayerState;
enum class EAutoPossessAI : uint8 { Disabled, PlacedInWorld, Spawned, PlacedInWorldOrSpawned };
class APawn : public AActor
{
	UE_STUB_CLASS(APawn, AActor)
	uint32 bUseControllerRotationPitch : 1; uint32 bUseControllerRotationYaw : 1; uint32 bUseControllerRotationRoll : 1; float BaseEyeHeight; TEnumAsByte<EAutoReceiveInput::Type> AutoPossessPlayer; EAutoPossessAI AutoPossessAI; TSubclassOf<AController> AIControllerClass; TObjectPtr<AController> Controller;
	AController* GetController() const; template<class T> T* GetController() const { return Cast<T>(GetController()); } FRotator GetControlRotation() const; virtual FVector GetPawnViewLocation() const; virtual FRotator GetViewRotation() const; virtual FRotator GetBaseAimRotation() const; virtual UPawnMovementComponent* GetMovementComponent() const; virtual void AddMovementInput(FVector WorldDirection, float ScaleValue = 1.f, bool bForce = false); virtual FVector ConsumeMovementInputVector(); virtual void AddControllerPitchInput(float); virtual void AddControllerYawInput(float); virtual void SetupPlayerInputComponent(UInputComponent*); virtual void PossessedBy(AController*); virtual void UnPossessed(); virtual void SpawnDefaultController(); bool IsLocallyControlled() const; bool IsPlayerControlled() const; bool IsPawnControlled() const; bool IsBotControlled() const; virtual void NotifyControllerChanged(); virtual void PawnClientRestart(); virtual void FaceRotation(FRotator, float = 0.f);
private: TObjectPtr<APlayerState> PlayerState;
};

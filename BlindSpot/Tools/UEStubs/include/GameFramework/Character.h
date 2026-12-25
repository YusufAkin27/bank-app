// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "GameFramework/Pawn.h"
class USkeletalMeshComponent; class UCapsuleComponent; class UCharacterMovementComponent;
DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FCharacterMovementUpdatedSignature, float, DeltaSeconds, FVector, OldLocation, FVector, OldVelocity)
class ACharacter : public APawn
{
	UE_STUB_CLASS(ACharacter, APawn)
	static FName MeshComponentName; static FName CharacterMovementComponentName; static FName CapsuleComponentName; float CrouchedEyeHeight; float JumpMaxHoldTime; int32 JumpMaxCount; uint32 bPressedJump : 1; FCharacterMovementUpdatedSignature OnCharacterMovementUpdated;
	USkeletalMeshComponent* GetMesh() const; UCharacterMovementComponent* GetCharacterMovement() const; template<class T> T* GetCharacterMovement() const { return nullptr; } UCapsuleComponent* GetCapsuleComponent() const; bool IsCrouched() const; virtual void Jump(); virtual void StopJumping(); virtual bool CanCrouch() const; virtual void Crouch(bool bClientSimulation = false); virtual void UnCrouch(bool bClientSimulation = false); virtual void OnStartCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust); virtual void OnEndCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust); virtual void Landed(const FHitResult& Hit); virtual void Falling(); virtual void LaunchCharacter(FVector, bool, bool); virtual float PlayAnimMontage(class UAnimMontage*, float = 1.f, FName = NAME_None); virtual void OnMovementModeChanged(EMovementMode, uint8 = 0); virtual void RecalculateBaseEyeHeight();
private: TObjectPtr<USkeletalMeshComponent> Mesh; TObjectPtr<UCharacterMovementComponent> CharacterMovement; TObjectPtr<UCapsuleComponent> CapsuleComponent; uint32 bIsCrouched : 1;
};

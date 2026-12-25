// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "GameFramework/Actor.h"
class ACharacter;
class AController : public AActor
{
	UE_STUB_CLASS(AController, AActor)
	APawn* GetPawn() const; template<class T> T* GetPawn() const { return Cast<T>(GetPawn()); } virtual void SetPawn(APawn*); ACharacter* GetCharacter() const; virtual void Possess(APawn*) final; virtual void UnPossess() final; virtual FRotator GetControlRotation() const; virtual void SetControlRotation(const FRotator&); virtual FRotator GetDesiredRotation() const; virtual void StopMovement(); virtual void GetPlayerViewPoint(FVector& Location, FRotator& Rotation) const; virtual bool LineOfSightTo(const AActor* Other, FVector ViewPoint = FVector(ForceInit), bool bAlternateChecks = false) const; virtual AActor* GetViewTarget() const; bool IsLocalController() const; bool IsPlayerController() const; bool IsLocalPlayerController() const; virtual void SetIgnoreMoveInput(bool); virtual void SetIgnoreLookInput(bool); virtual void ResetIgnoreInputFlags(); TObjectPtr<class APlayerState> PlayerState; FName StateName;
protected: virtual void OnPossess(APawn* InPawn); virtual void OnUnPossess(); FRotator ControlRotation;
private: TObjectPtr<APawn> Pawn; TObjectPtr<ACharacter> Character;
};

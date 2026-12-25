// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/ActorComponent.h"
#include "AI/Navigation/NavigationTypes.h"
#include "Engine/HitResult.h"
class UMovementComponent : public UActorComponent { UE_STUB_CLASS(UMovementComponent, UActorComponent) TObjectPtr<USceneComponent> UpdatedComponent; FVector Velocity; virtual float GetMaxSpeed() const; virtual void StopMovementImmediately(); virtual void SetUpdatedComponent(USceneComponent*); virtual bool IsMovingOnGround() const; virtual bool IsFalling() const; virtual bool IsCrouching() const; virtual bool IsFlying() const; virtual bool IsSwimming() const; };
class UNavMovementComponent : public UMovementComponent { UE_STUB_CLASS(UNavMovementComponent, UMovementComponent) FNavAgentProperties NavAgentProps; const FNavAgentProperties& GetNavAgentPropertiesRef() const; FNavAgentProperties& GetNavAgentPropertiesRef(); };
class UPawnMovementComponent : public UNavMovementComponent { UE_STUB_CLASS(UPawnMovementComponent, UNavMovementComponent) class APawn* GetPawnOwner() const; virtual void AddInputVector(FVector, bool = false); };

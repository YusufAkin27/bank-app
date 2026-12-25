// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/EngineTypes.h"
struct FBodyInstance { UE_STUB_STRUCT(FBodyInstance) uint8 bUseCCD : 1; uint8 bNotifyRigidBodyCollision : 1; uint8 bSimulatePhysics : 1; uint8 bStartAwake : 1; uint8 bAutoWeld : 1; uint8 bOverrideMass : 1; uint8 bEnableGravity : 1; float LinearDamping; float AngularDamping; float MassScale; float MaxAngularVelocity; void SetMassOverride(float, bool = true); float GetBodyMass() const; void SetUseCCD(bool); };

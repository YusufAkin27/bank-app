// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/DeveloperSettings.h"
#include "Engine/EngineTypes.h"
class UCollisionProfile : public UDeveloperSettings { UE_STUB_CLASS(UCollisionProfile, UDeveloperSettings) static UCollisionProfile* Get(); static FName NoCollision_ProfileName; static FName BlockAll_ProfileName; static FName PhysicsActor_ProfileName; static FName BlockAllDynamic_ProfileName; static FName Pawn_ProfileName; static FName Vehicle_ProfileName; static FName DefaultProjectile_ProfileName; };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "Engine/EngineTypes.h"
class UPhysicalMaterial : public UObject { UE_STUB_CLASS(UPhysicalMaterial, UObject) TEnumAsByte<EPhysicalSurface> SurfaceType; float Friction; float Restitution; float Density; static EPhysicalSurface DetermineSurfaceType(const UPhysicalMaterial*); };

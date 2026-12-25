// Hand-written mock for syntax checks, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
struct FRHIGlobals { struct FRayTracing { bool Supported = false; bool SupportsShaders = false; } RayTracing; };
extern FRHIGlobals GRHIGlobals;

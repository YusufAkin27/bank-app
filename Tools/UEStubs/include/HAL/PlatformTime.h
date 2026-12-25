// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreTypes.h"
struct FPlatformTime { static double Seconds(); static uint32 Cycles(); static uint64 Cycles64(); static double ToSeconds64(uint64); };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/ObjectMacros.h"
struct FTimerHandle { UE_STUB_STRUCT(FTimerHandle) bool IsValid() const; void Invalidate(); bool operator==(const FTimerHandle&) const = default; uint64 Handle = 0; };

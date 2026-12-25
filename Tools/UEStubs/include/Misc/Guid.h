// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Containers/UnrealString.h"
struct FGuid { FGuid(); static FGuid NewGuid(); bool IsValid() const; FString ToString() const; bool operator==(const FGuid&) const = default; uint32 A = 0; };

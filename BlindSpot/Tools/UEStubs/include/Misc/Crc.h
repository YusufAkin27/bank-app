// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
struct FCrc { static uint32 MemCrc32(const void*, int32, uint32 = 0); template<class C> static uint32 StrCrc32(const C*, uint32 = 0) { return 0; } };

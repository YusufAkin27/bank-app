// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
DECLARE_DELEGATE_RetVal_OneParam(bool, FTickerDelegate, float)
class FTSTicker { public: struct FElement; using FDelegateHandle = TWeakPtr<FElement>; static FTSTicker& GetCoreTicker(); FDelegateHandle AddTicker(const FTickerDelegate&, float InDelay = 0.f); static void RemoveTicker(FDelegateHandle); };

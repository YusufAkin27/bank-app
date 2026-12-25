// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
class ULevel : public UObject { UE_STUB_CLASS(ULevel, UObject) TArray<TObjectPtr<AActor>> Actors; };

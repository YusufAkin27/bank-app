// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/EngineTypes.h"
struct FDamageEvent { FDamageEvent(); explicit FDamageEvent(TSubclassOf<class UDamageType>); virtual ~FDamageEvent(); TSubclassOf<UDamageType> DamageTypeClass; }; struct FPointDamageEvent : FDamageEvent {};

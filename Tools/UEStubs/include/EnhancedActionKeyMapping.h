// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "InputCoreTypes.h"
#include "UObject/Object.h"
class UInputAction; class UInputModifier; class UInputTrigger;
struct FEnhancedActionKeyMapping { TArray<TObjectPtr<UInputTrigger>> Triggers; TArray<TObjectPtr<UInputModifier>> Modifiers; TObjectPtr<const UInputAction> Action; FKey Key; };

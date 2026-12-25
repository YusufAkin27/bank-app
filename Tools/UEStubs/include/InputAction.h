// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "InputActionValue.h"
#include "InputTriggers.h"
class UInputModifier;
class UInputAction : public UObject { UE_STUB_CLASS(UInputAction, UObject) FText ActionDescription; bool bConsumeInput; bool bTriggerWhenPaused; bool bReserveAllMappings; EInputActionValueType ValueType; TArray<TObjectPtr<UInputTrigger>> Triggers; TArray<TObjectPtr<UInputModifier>> Modifiers; };
struct FInputActionInstance { FInputActionValue GetValue() const; ETriggerEvent GetTriggerEvent() const; float GetElapsedTime() const; float GetTriggeredTime() const; const UInputAction* GetSourceAction() const; };

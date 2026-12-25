// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "InputActionValue.h"
enum class ETriggerEvent : uint8 { None = 0, Triggered = 1, Started = 2, Ongoing = 4, Canceled = 8, Completed = 16 };
class UInputTrigger : public UObject { UE_STUB_CLASS(UInputTrigger, UObject) float ActuationThreshold; };

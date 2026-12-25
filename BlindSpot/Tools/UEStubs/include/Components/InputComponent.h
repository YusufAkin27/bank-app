// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/ActorComponent.h"
#include "InputCoreTypes.h"
class UInputComponent : public UActorComponent { UE_STUB_CLASS(UInputComponent, UActorComponent) int32 Priority; uint8 bBlockInput : 1; void ClearActionBindings(); };

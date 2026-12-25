// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "EnhancedInputSubsystemInterface.h"
#include "Subsystems/LocalPlayerSubsystem.h"
class UEnhancedInputLocalPlayerSubsystem : public ULocalPlayerSubsystem, public IEnhancedInputSubsystemInterface { UE_STUB_CLASS(UEnhancedInputLocalPlayerSubsystem, ULocalPlayerSubsystem) };

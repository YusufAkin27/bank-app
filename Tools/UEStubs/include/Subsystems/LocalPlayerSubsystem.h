// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Subsystems/Subsystem.h"
class ULocalPlayer;
class ULocalPlayerSubsystem : public USubsystem { UE_STUB_CLASS(ULocalPlayerSubsystem, USubsystem) ULocalPlayer* GetLocalPlayerChecked() const; ULocalPlayer* GetLocalPlayer() const; };

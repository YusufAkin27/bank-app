// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Subsystems/Subsystem.h"
class UGameInstance;
class UGameInstanceSubsystem : public USubsystem { UE_STUB_CLASS(UGameInstanceSubsystem, USubsystem) UGameInstance* GetGameInstance() const; };

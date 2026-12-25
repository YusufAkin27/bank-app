// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Subsystems/Subsystem.h"
class FSubsystemCollectionBase { public: USubsystem* InitializeDependency(TSubclassOf<USubsystem>); template<class T> T* InitializeDependency() { return nullptr; } };

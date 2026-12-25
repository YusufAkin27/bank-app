// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
class FSubsystemCollectionBase;
class USubsystem : public UObject { UE_STUB_CLASS(USubsystem, UObject) virtual bool ShouldCreateSubsystem(UObject* Outer) const; virtual void Initialize(FSubsystemCollectionBase& Collection); virtual void Deinitialize(); };

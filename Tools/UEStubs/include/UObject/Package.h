// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
class UPackage : public UObject { UE_STUB_CLASS(UPackage, UObject) };
UPackage* GetTransientPackage();

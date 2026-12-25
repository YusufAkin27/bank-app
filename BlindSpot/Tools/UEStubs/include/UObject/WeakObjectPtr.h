// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/WeakObjectPtrTemplates.h"
struct FWeakObjectPtr { UObject* Get() const; bool IsValid() const; };

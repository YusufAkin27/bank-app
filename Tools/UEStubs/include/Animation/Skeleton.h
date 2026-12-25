// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
class USkeleton : public UObject { UE_STUB_CLASS(USkeleton, UObject) const struct FReferenceSkeleton& GetReferenceSkeleton() const; };

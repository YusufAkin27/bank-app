// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Interface.h"
class UBlendableInterface : public UInterface { UE_STUB_CLASS(UBlendableInterface, UInterface) }; class IBlendableInterface { public: using UClassType = UBlendableInterface; virtual ~IBlendableInterface() {} };

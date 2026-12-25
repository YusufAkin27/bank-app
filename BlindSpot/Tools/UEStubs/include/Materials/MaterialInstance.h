// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Materials/MaterialInterface.h"
class UMaterialInstance : public UMaterialInterface { UE_STUB_CLASS(UMaterialInstance, UMaterialInterface) TObjectPtr<UMaterialInterface> Parent; };

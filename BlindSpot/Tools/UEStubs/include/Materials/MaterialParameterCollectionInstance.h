// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
class UMaterialParameterCollection;
class UMaterialParameterCollectionInstance : public UObject { UE_STUB_CLASS(UMaterialParameterCollectionInstance, UObject) bool SetScalarParameterValue(FName, float); bool SetVectorParameterValue(FName, const FLinearColor&); bool GetScalarParameterValue(FName, float&) const; };

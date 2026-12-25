// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Materials/MaterialInstance.h"
class UMaterialInstanceDynamic : public UMaterialInstance { UE_STUB_CLASS(UMaterialInstanceDynamic, UMaterialInstance) void SetScalarParameterValue(FName, float); void SetVectorParameterValue(FName, FLinearColor); void SetTextureParameterValue(FName, UTexture*); void SetRuntimeVirtualTextureParameterValue(FName, class URuntimeVirtualTexture*); void ClearParameterValues(); static UMaterialInstanceDynamic* Create(UMaterialInterface* ParentMaterial, UObject* InOuter); static UMaterialInstanceDynamic* Create(UMaterialInterface* ParentMaterial, UObject* InOuter, FName Name); };

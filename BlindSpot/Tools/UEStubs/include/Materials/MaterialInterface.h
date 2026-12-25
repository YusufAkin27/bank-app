// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "Engine/BlendableInterface.h"
class UTexture; class UPhysicalMaterial; class UMaterial;
struct FHashedMaterialParameterInfo { FHashedMaterialParameterInfo(const TCHAR*); FHashedMaterialParameterInfo(const FName&); };
class UMaterialInterface : public UObject, public IBlendableInterface { UE_STUB_CLASS(UMaterialInterface, UObject) bool GetScalarParameterValue(const FHashedMaterialParameterInfo&, float& OutValue, bool = false) const; bool GetVectorParameterValue(const FHashedMaterialParameterInfo&, FLinearColor& OutValue, bool = false) const; bool GetTextureParameterValue(const FHashedMaterialParameterInfo&, UTexture*& OutValue, bool = false) const; virtual UPhysicalMaterial* GetPhysicalMaterial() const; UMaterial* GetMaterial(); const UMaterial* GetMaterial() const; };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/PrimitiveComponent.h"
class UMeshComponent : public UPrimitiveComponent { UE_STUB_CLASS(UMeshComponent, UPrimitiveComponent) TArray<TObjectPtr<UMaterialInterface>> OverrideMaterials; virtual TArray<UMaterialInterface*> GetMaterials() const; void SetScalarParameterValueOnMaterials(const FName, const float); void SetVectorParameterValueOnMaterials(const FName, const FVector); void EmptyOverrideMaterials(); void SetOverlayMaterial(UMaterialInterface*); void PrestreamTextures(float, bool, int32 = 0); };

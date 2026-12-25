// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/LocalLightComponent.h"
class UPointLightComponent : public ULocalLightComponent { UE_STUB_CLASS(UPointLightComponent, ULocalLightComponent) uint32 bUseInverseSquaredFalloff : 1; float LightFalloffExponent; float SourceRadius; float SoftSourceRadius; float SourceLength; void SetUseInverseSquaredFalloff(bool); void SetLightFalloffExponent(float); void SetSourceRadius(float); void SetSoftSourceRadius(float); void SetSourceLength(float); };

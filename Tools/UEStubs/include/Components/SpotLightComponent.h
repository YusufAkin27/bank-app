// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/PointLightComponent.h"
class USpotLightComponent : public UPointLightComponent { UE_STUB_CLASS(USpotLightComponent, UPointLightComponent) float InnerConeAngle; float OuterConeAngle; void SetInnerConeAngle(float); void SetOuterConeAngle(float); float GetHalfConeAngle() const; float GetCosHalfConeAngle() const; };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/LightComponent.h"
#include "Engine/Scene.h"
class ULocalLightComponent : public ULightComponent { UE_STUB_CLASS(ULocalLightComponent, ULightComponent) ELightUnits IntensityUnits; float AttenuationRadius; float InverseExposureBlend; void SetAttenuationRadius(float); void SetIntensityUnits(ELightUnits); static float GetUnitsConversionFactor(ELightUnits SrcUnits, ELightUnits TargetUnits, float CosHalfConeAngle = -1); };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/SceneComponent.h"
class ULightComponentBase : public USceneComponent { UE_STUB_CLASS(ULightComponentBase, USceneComponent) float Intensity; FColor LightColor; uint32 bAffectsWorld : 1; uint32 CastShadows : 1; uint32 CastStaticShadows : 1; uint32 CastDynamicShadows : 1; uint32 bAffectTranslucentLighting : 1; uint32 bCastVolumetricShadow : 1; uint32 bAffectReflection : 1; uint32 bAffectGlobalIllumination : 1; float IndirectLightingIntensity; float VolumetricScatteringIntensity; void SetCastShadows(bool); FLinearColor GetLightColor() const; void SetCastVolumetricShadow(bool); void SetAffectReflection(bool); void SetAffectGlobalIllumination(bool); };

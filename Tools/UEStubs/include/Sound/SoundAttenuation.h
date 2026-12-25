// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/Attenuation.h"
#include "Engine/EngineTypes.h"
enum class EReverbSendMethod : uint8 { Linear, CustomCurve, Manual };
struct FSoundAttenuationSettings : FBaseAttenuationSettings { UE_STUB_STRUCT(FSoundAttenuationSettings) uint8 bAttenuate : 1; uint8 bSpatialize : 1; uint8 bAttenuateWithLPF : 1; uint8 bEnableOcclusion : 1; uint8 bEnableReverbSend : 1; uint8 bApplyNormalizationToStereoSounds : 1; uint8 bEnableLogFrequencyScaling : 1; uint8 bUseComplexCollisionForOcclusion : 1; float LPFRadiusMin; float LPFRadiusMax; float LPFFrequencyAtMin; float LPFFrequencyAtMax; EReverbSendMethod ReverbSendMethod; float ReverbWetLevelMin; float ReverbWetLevelMax; float ReverbDistanceMin; float ReverbDistanceMax; float ManualReverbSendLevel; TEnumAsByte<ECollisionChannel> OcclusionTraceChannel; float OcclusionLowPassFilterFrequency; float OcclusionVolumeAttenuation; float OcclusionInterpolationTime; };
class USoundAttenuation : public UObject { UE_STUB_CLASS(USoundAttenuation, UObject) FSoundAttenuationSettings Attenuation; };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Sound/SoundEffectSubmix.h"
enum class ESubmixEffectDynamicsProcessorType : uint8 { Compressor, Limiter, Expander, Gate, UpwardsCompressor, Count };
struct FSubmixEffectDynamicsProcessorSettings { ESubmixEffectDynamicsProcessorType DynamicsProcessorType; float LookAheadMsec; float AttackTimeMsec; float ReleaseTimeMsec; float ThresholdDb; float Ratio; float KneeBandwidthDb; float InputGainDb; float OutputGainDb; };
class USubmixEffectDynamicsProcessorPreset : public USoundEffectSubmixPreset { UE_STUB_CLASS(USubmixEffectDynamicsProcessorPreset, USoundEffectSubmixPreset) void SetSettings(const FSubmixEffectDynamicsProcessorSettings&); FSubmixEffectDynamicsProcessorSettings GetSettings() const; };

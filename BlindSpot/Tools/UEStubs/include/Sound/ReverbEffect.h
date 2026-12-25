// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
class UReverbEffect : public UObject { UE_STUB_CLASS(UReverbEffect, UObject) bool bBypassEarlyReflections; float ReflectionsDelay; float GainHF; float ReflectionsGain; bool bBypassLateReflections; float LateDelay; float DecayTime; float Density; float Diffusion; float AirAbsorptionGainHF; float DecayHFRatio; float LateGain; float Gain; float RoomRolloffFactor; };

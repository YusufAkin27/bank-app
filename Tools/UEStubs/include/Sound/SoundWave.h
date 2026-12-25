// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Sound/SoundBase.h"
class USoundWave : public USoundBase { UE_STUB_CLASS(USoundWave, USoundBase) uint8 bLooping : 1; int32 NumChannels; float Volume; float Pitch; };

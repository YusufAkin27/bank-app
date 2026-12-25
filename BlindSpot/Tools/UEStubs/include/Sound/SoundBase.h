// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "Engine/EngineTypes.h"
class USoundAttenuation;
class USoundBase : public UObject { UE_STUB_CLASS(USoundBase, UObject) virtual float GetDuration() const; float Duration; virtual bool IsLooping() const; TObjectPtr<USoundAttenuation> AttenuationSettings; };

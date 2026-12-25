// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/EngineTypes.h"
struct FAISenseID { bool IsValid() const; bool operator==(const FAISenseID&) const; bool operator!=(const FAISenseID&) const; };
struct FAIStimulus { UE_STUB_STRUCT(FAIStimulus) float Strength; FVector StimulusLocation; FVector ReceiverLocation; FName Tag; FAISenseID Type; float GetAge() const; bool IsExpired() const; bool WasSuccessfullySensed() const; bool IsActive() const; bool IsValid() const; };

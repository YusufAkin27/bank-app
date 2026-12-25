// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "Perception/AIPerceptionTypes.h"
class UAISense : public UObject { UE_STUB_CLASS(UAISense, UObject) template<class T> static FAISenseID GetSenseID() { static_assert(std::is_base_of_v<UAISense, T>); return {}; } static FAISenseID GetSenseID(const TSubclassOf<UAISense>); };

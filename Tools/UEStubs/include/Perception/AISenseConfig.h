// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
class UAISense;
struct FAISenseAffiliationFilter { uint32 bDetectEnemies : 1; uint32 bDetectNeutrals : 1; uint32 bDetectFriendlies : 1; };
class UAISenseConfig : public UObject { UE_STUB_CLASS(UAISenseConfig, UObject) void SetMaxAge(float); void SetStartsEnabled(bool); protected: float MaxAge; };

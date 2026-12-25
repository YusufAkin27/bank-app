// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "GameFramework/Info.h"
class AWorldSettings : public AInfo { UE_STUB_CLASS(AWorldSettings, AInfo) float KillZ; float TimeDilation; float WorldToMeters; void SetTimeDilation(float); virtual float GetEffectiveTimeDilation() const; TSubclassOf<class AGameModeBase> DefaultGameMode; };

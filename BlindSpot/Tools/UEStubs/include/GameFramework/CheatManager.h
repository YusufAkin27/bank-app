// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
class APlayerController;
class UCheatManager : public UObject { UE_STUB_CLASS(UCheatManager, UObject) APlayerController* GetOuterAPlayerController() const; virtual UWorld* GetWorld() const override; virtual void InitCheatManager(); virtual void God(); virtual void Fly(); virtual void Walk(); virtual void Ghost(); virtual void Teleport(); virtual void ChangeSize(float); virtual void DamageTarget(float); virtual void Slomo(float); virtual void Summon(const FString&); };

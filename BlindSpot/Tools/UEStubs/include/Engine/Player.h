// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
class APlayerController;
class UPlayer : public UObject { UE_STUB_CLASS(UPlayer, UObject) TObjectPtr<APlayerController> PlayerController; APlayerController* GetPlayerController(const UWorld* const) const; FString ConsoleCommand(const FString&, bool = true); };

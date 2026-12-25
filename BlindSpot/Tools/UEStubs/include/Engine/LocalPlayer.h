// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/Player.h"
#include "Subsystems/LocalPlayerSubsystem.h"
#include "Subsystems/SubsystemCollection.h"
class ULocalPlayer : public UPlayer { UE_STUB_CLASS(ULocalPlayer, UPlayer) TObjectPtr<class UGameViewportClient> ViewportClient; template<class T> T* GetSubsystem() const { static_assert(std::is_base_of_v<ULocalPlayerSubsystem, T>); (void)T::StaticClass(); return nullptr; } template<class T> static T* GetSubsystem(const ULocalPlayer*) { return nullptr; } class UGameInstance* GetGameInstance() const; };

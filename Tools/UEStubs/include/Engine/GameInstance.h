// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Subsystems/SubsystemCollection.h"
class FTimerManager; class ULocalPlayer; class UGameViewportClient; class APlayerController;
class UGameInstance : public UObject { UE_STUB_CLASS(UGameInstance, UObject) virtual UWorld* GetWorld() const override; virtual void Init(); virtual void Shutdown(); virtual void OnStart(); virtual void StartGameInstance(); template<class T> T* GetSubsystem() const { static_assert(std::is_base_of_v<UGameInstanceSubsystem, T>, "UGameInstance::GetSubsystem takes a game instance subsystem"); (void)T::StaticClass(); return nullptr; } template<class T> static T* GetSubsystem(const UGameInstance*) { return nullptr; } FTimerManager& GetTimerManager() const; ULocalPlayer* GetFirstGamePlayer() const; APlayerController* GetFirstLocalPlayerController(const UWorld* = nullptr) const; UGameViewportClient* GetGameViewportClient() const; const TArray<ULocalPlayer*>& GetLocalPlayers() const; };

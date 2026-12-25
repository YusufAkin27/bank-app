// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Subsystems/Subsystem.h"
#include "Tickable.h"
#include "Engine/EngineBaseTypes.h"
class UWorldSubsystem : public USubsystem { UE_STUB_CLASS(UWorldSubsystem, USubsystem) virtual UWorld* GetWorld() const override final; UWorld& GetWorldRef() const; virtual void PostInitialize(); virtual void OnWorldBeginPlay(UWorld& InWorld); virtual void OnWorldComponentsUpdated(UWorld&); virtual void PreDeinitialize(); protected: virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const; };
class UTickableWorldSubsystem : public UWorldSubsystem, public FTickableGameObject { UE_STUB_CLASS(UTickableWorldSubsystem, UWorldSubsystem) virtual UWorld* GetTickableGameObjectWorld() const override; virtual ETickableTickType GetTickableTickType() const override; virtual void Tick(float DeltaTime) override; virtual TStatId GetStatId() const override = 0; virtual void Initialize(FSubsystemCollectionBase&) override; virtual void Deinitialize() override; bool IsInitialized() const; };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "Engine/EngineBaseTypes.h"
#include "Subsystems/Subsystem.h"
class UGameUserSettings; class UGameViewportClient; class UFont; class APlayerController;
enum class EGetWorldErrorMode { ReturnNull, LogAndReturnNull, Assert };
class UEngine : public UObject { UE_STUB_CLASS(UEngine, UObject) DECLARE_MULTICAST_DELEGATE_ThreeParams(FOnTravelFailure, UWorld*, ETravelFailure::Type, const FString&) FOnTravelFailure& OnTravelFailure(); UGameUserSettings* GetGameUserSettings(); const UGameUserSettings* GetGameUserSettings() const; UWorld* GetWorldFromContextObject(const UObject*, EGetWorldErrorMode) const; UWorld* GetWorldFromContextObjectChecked(const UObject*) const; TObjectPtr<UGameViewportClient> GameViewport; float DisplayGamma; float NearClipPlane; void AddOnScreenDebugMessage(uint64, float, FColor, const FString&, bool = true, const FVector2D& = FVector2D::UnitVector); bool Exec(UWorld*, const TCHAR*); template<class T> T* GetEngineSubsystem() const { return nullptr; } static UFont* GetSmallFont(); static UFont* GetLargeFont(); APlayerController* GetFirstLocalPlayerController(const UWorld*); void ForceGarbageCollection(bool = false); void SetMaxFPS(float); float GetMaxFPS() const; };
extern UEngine* GEngine;

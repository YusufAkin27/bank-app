// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
enum class ETickableTickType : uint8 { Conditional, Always, Never, NewObject };
class FTickableObjectBase { public: virtual ~FTickableObjectBase() {} virtual void Tick(float DeltaTime) = 0; virtual ETickableTickType GetTickableTickType() const { return ETickableTickType::Always; } virtual bool IsTickable() const { return true; } virtual TStatId GetStatId() const = 0; };
class FTickableGameObject : public FTickableObjectBase { public: virtual UWorld* GetTickableGameObjectWorld() const { return nullptr; } virtual bool IsTickableWhenPaused() const { return false; } virtual bool IsTickableInEditor() const { return false; } };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/ScriptViewportClient.h"
#include "Engine/EngineBaseTypes.h"
#include "UnrealClient.h"
class SWidget; class SWindow;
typedef TMulticastDelegate<void(int32, int32, const TArray<FColor>&)> FOnScreenshotCaptured;
class UGameViewportClient : public UObject { UE_STUB_CLASS(UGameViewportClient, UObject) static FOnScreenshotCaptured& OnScreenshotCaptured(); void GetViewportSize(FVector2D&) const; virtual void AddViewportWidgetContent(TSharedRef<SWidget>, const int32 = 0); void RemoveViewportWidgetContent(TSharedRef<SWidget>); virtual void SetMouseCaptureMode(EMouseCaptureMode); void SetMouseLockMode(EMouseLockMode); FViewport* Viewport; float GetDPIScale() const; void SetForceDisableSplitscreen(const bool); };

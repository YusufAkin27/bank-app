// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/SceneCaptureComponent.h"
#include "Camera/CameraTypes.h"
class UTextureRenderTarget2D;
class USceneCaptureComponent2D : public USceneCaptureComponent { UE_STUB_CLASS(USceneCaptureComponent2D, USceneCaptureComponent) TEnumAsByte<ECameraProjectionMode::Type> ProjectionType; float FOVAngle; float OrthoWidth; TObjectPtr<UTextureRenderTarget2D> TextureTarget; FPostProcessSettings PostProcessSettings; float PostProcessBlendWeight; uint32 bOverride_CustomNearClippingPlane : 1; float CustomNearClippingPlane; bool bUseCustomProjectionMatrix; FMatrix CustomProjectionMatrix; bool bEnableClipPlane; FVector ClipPlaneBase; FVector ClipPlaneNormal; void CaptureScene(); void CaptureSceneDeferred(); };

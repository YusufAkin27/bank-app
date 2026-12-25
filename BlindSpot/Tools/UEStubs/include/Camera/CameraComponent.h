// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/SceneComponent.h"
#include "Engine/Scene.h"
#include "Camera/CameraTypes.h"
class UCameraComponent : public USceneComponent { UE_STUB_CLASS(UCameraComponent, USceneComponent) float FieldOfView; float AspectRatio; uint8 bConstrainAspectRatio : 1; uint8 bUsePawnControlRotation : 1; uint8 bLockToHmd : 1; uint8 bEnableFirstPersonFieldOfView : 1; uint8 bEnableFirstPersonScale : 1; float FirstPersonFieldOfView; float FirstPersonScale; float PostProcessBlendWeight; FPostProcessSettings PostProcessSettings; virtual void SetFieldOfView(float); void SetAspectRatio(float); void SetConstraintAspectRatio(bool); void SetPostProcessBlendWeight(float); void SetFirstPersonFieldOfView(float); void SetFirstPersonScale(float); void SetEnableFirstPersonFieldOfView(bool); void SetEnableFirstPersonScale(bool); virtual void GetCameraView(float, FMinimalViewInfo&); void AddOrUpdateBlendable(TScriptInterface<IBlendableInterface>, float = 1.f); };

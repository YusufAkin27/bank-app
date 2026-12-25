// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "GameFramework/Actor.h"
#include "Camera/CameraTypes.h"
class APlayerCameraManager : public AActor { UE_STUB_CLASS(APlayerCameraManager, AActor) float DefaultFOV; float ViewPitchMin; float ViewPitchMax; float ViewYawMin; float ViewYawMax; TObjectPtr<class APlayerController> PCOwner; virtual FVector GetCameraLocation() const; virtual FRotator GetCameraRotation() const; virtual float GetFOVAngle() const; virtual void SetFOV(float); virtual void SetManualCameraFade(float, FLinearColor, bool); virtual void StartCameraFade(float, float, float, FLinearColor, bool = false, bool = false); virtual void StopCameraFade(); AActor* GetViewTarget() const; virtual const FMinimalViewInfo& GetCameraCacheView() const; void SetGameCameraCutThisFrame(); };

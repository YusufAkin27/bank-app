// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "Engine/BlendableInterface.h"
#include "Engine/EngineTypes.h"
enum class ELightUnits : uint8 { Unitless, Candelas, Lumens, EV, Nits };
enum EAutoExposureMethod : int { AEM_Histogram, AEM_Basic, AEM_Manual, AEM_MAX };
namespace EDynamicGlobalIlluminationMethod { enum Type : int { None, Lumen, ScreenSpace, Plugin }; } namespace EReflectionMethod { enum Type : int { None, Lumen, ScreenSpace }; }
struct FWeightedBlendable { float Weight; TObjectPtr<UObject> Object; FWeightedBlendable(); FWeightedBlendable(float, UObject*); };
struct FWeightedBlendables { TArray<FWeightedBlendable> Array; };
struct FPostProcessSettings
{
	UE_STUB_STRUCT(FPostProcessSettings) FPostProcessSettings();
#define UE_STUB_PP(T, N) uint8 bOverride_##N : 1; T N;
	UE_STUB_PP(float, WhiteTemp) UE_STUB_PP(float, WhiteTint) UE_STUB_PP(FVector4, ColorSaturation) UE_STUB_PP(FVector4, ColorContrast) UE_STUB_PP(FVector4, ColorGamma) UE_STUB_PP(FVector4, ColorGain) UE_STUB_PP(FVector4, ColorOffset) UE_STUB_PP(FVector4, ColorSaturationShadows) UE_STUB_PP(FVector4, ColorGainShadows) UE_STUB_PP(FVector4, ColorGainHighlights)
	UE_STUB_PP(float, VignetteIntensity) UE_STUB_PP(float, SceneFringeIntensity) UE_STUB_PP(float, ChromaticAberrationStartOffset) UE_STUB_PP(float, FilmGrainIntensity) UE_STUB_PP(float, FilmGrainIntensityShadows) UE_STUB_PP(float, FilmGrainIntensityMidtones) UE_STUB_PP(float, FilmGrainIntensityHighlights) UE_STUB_PP(float, FilmGrainTexelSize) UE_STUB_PP(FLinearColor, SceneColorTint) UE_STUB_PP(float, BloomIntensity) UE_STUB_PP(float, BloomThreshold) UE_STUB_PP(float, MotionBlurAmount) UE_STUB_PP(float, MotionBlurMax)
	UE_STUB_PP(float, AutoExposureBias) UE_STUB_PP(float, AutoExposureMinBrightness) UE_STUB_PP(float, AutoExposureMaxBrightness) UE_STUB_PP(float, AutoExposureSpeedUp) UE_STUB_PP(float, AutoExposureSpeedDown) UE_STUB_PP(TEnumAsByte<EAutoExposureMethod>, AutoExposureMethod) uint8 bOverride_AutoExposureApplyPhysicalCameraExposure : 1; uint8 AutoExposureApplyPhysicalCameraExposure : 1;
	UE_STUB_PP(float, LensFlareIntensity) UE_STUB_PP(float, AmbientOcclusionIntensity) UE_STUB_PP(float, AmbientOcclusionRadius) UE_STUB_PP(TEnumAsByte<EDynamicGlobalIlluminationMethod::Type>, DynamicGlobalIlluminationMethod) UE_STUB_PP(TEnumAsByte<EReflectionMethod::Type>, ReflectionMethod) UE_STUB_PP(float, LumenSceneLightingQuality) UE_STUB_PP(float, LumenFinalGatherQuality) UE_STUB_PP(float, LumenReflectionQuality) UE_STUB_PP(float, LumenSceneDetail) UE_STUB_PP(float, DepthOfFieldFstop) UE_STUB_PP(float, DepthOfFieldFocalDistance) UE_STUB_PP(float, DepthOfFieldSensorWidth) UE_STUB_PP(float, CameraShutterSpeed) UE_STUB_PP(float, CameraISO) UE_STUB_PP(float, IndirectLightingIntensity)
	FWeightedBlendables WeightedBlendables; void AddBlendable(TScriptInterface<IBlendableInterface>, float); void SetBaseValues();
};
enum ESceneCaptureSource : int { SCS_SceneColorHDR, SCS_SceneColorHDRNoAlpha, SCS_FinalColorLDR, SCS_SceneColorSceneDepth, SCS_SceneDepth, SCS_DeviceDepth, SCS_Normal, SCS_BaseColor, SCS_FinalColorHDR, SCS_FinalToneCurveHDR, SCS_MAX };

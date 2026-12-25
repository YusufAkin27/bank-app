#include "UI/BSSettingsSubsystem.h"

#include "Audio/BSAudioSubsystem.h"
#include "AudioMixerBlueprintLibrary.h"
#include "BlindSpot.h"
#include "Blueprint/WidgetBlueprintLibrary.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/KismetSystemLibrary.h"
#include "RHI.h"
#include "Templates/Tuple.h"
#include "SubmixEffects/AudioMixerSubmixEffectDynamicsProcessor.h"
#include "UI/BSLocalization.h"

namespace
{
	const FName GrainVolumeTag(TEXT("BSSettingsGrain"));
	const FName FringeVolumeTag(TEXT("BSSettingsFringe"));
	const FName BrightnessVolumeTag(TEXT("BSSettingsBrightness"));

	IConsoleVariable* FindCVar(const TCHAR* Name) { return IConsoleManager::Get().FindConsoleVariable(Name); }

	/** SetByCode, because project and scalability settings would otherwise win over the player's choice. */
	void SetCVar(const TCHAR* Name, float Value)
	{
		if (IConsoleVariable* Var = FindCVar(Name)) { Var->Set(*FString::SanitizeFloat(Value, 0), ECVF_SetByCode); }
	}

	bool HasAny(std::initializer_list<const TCHAR*> Names)
	{
		for (const TCHAR* Name : Names) { if (FindCVar(Name)) { return true; } }
		return false;
	}
}

void UBSSettingsSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Collection.InitializeDependency(UBSAudioSubsystem::StaticClass());
	if (Settings.Language.IsEmpty()) { Settings.Language = BSLoc::SystemLanguage(); }
	Sanitise(Settings);
	Apply();
}

void UBSSettingsSubsystem::Deinitialize()
{
	if (bCompressorAdded && NightCompressor)
	{
		UAudioMixerBlueprintLibrary::RemoveMasterSubmixEffect(GetGameInstance(), NightCompressor);
	}
	Super::Deinitialize();
}

UGameUserSettings* UBSSettingsSubsystem::EngineSettings()
{
	return GEngine ? GEngine->GetGameUserSettings() : nullptr;
}

void UBSSettingsSubsystem::Sanitise(FBSUserSettings& S)
{
	for (int32* Level : { &S.ViewDistance, &S.Textures, &S.Shadows, &S.Reflections, &S.GlobalIllumination, &S.Effects, &S.Foliage, &S.AntiAliasing, &S.Fog })
	{
		*Level = FMath::Clamp(*Level, 0, 4);
	}
	S.RenderScale = FMath::Clamp(S.RenderScale, 50, 100);
	S.FrameLimit = S.FrameLimit <= 0 ? 0 : FMath::Clamp(S.FrameLimit, 30, 240);
	S.FilmGrain = BSLogic::ClampSetting(S.FilmGrain, 0.f, 1.f, 1.f);
	S.ChromaticAberration = BSLogic::ClampSetting(S.ChromaticAberration, 0.f, 1.f, 0.5f);
	S.Fov = BSLogic::ClampSetting(S.Fov, 65.f, 100.f, 74.f);
	S.Brightness = BSLogic::ClampSetting(S.Brightness, 0.7f, 1.5f, 1.f);
	S.Gamma = BSLogic::ClampSetting(S.Gamma, 1.6f, 2.8f, 2.2f);
	S.MasterVolume = BSLogic::ClampSetting(S.MasterVolume, 0.f, 1.f, 1.f);
	const int32 Known = S.Volumes.Num();
	S.Volumes.SetNum(static_cast<int32>(EBSSoundBus::UI) + 1);
	for (int32 I = 0; I < S.Volumes.Num(); ++I) { S.Volumes[I] = I < Known ? BSLogic::ClampSetting(S.Volumes[I], 0.f, 1.f, 1.f) : 1.f; }
	S.SubtitleScale = BSLogic::ClampSetting(S.SubtitleScale, 0.75f, 2.f, 1.f);
	S.HeadBob = BSLogic::ClampSetting(S.HeadBob, 0.f, 1.f, 1.f);
	S.CameraShake = BSLogic::ClampSetting(S.CameraShake, 0.f, 1.f, 1.f);
	S.MouseSensitivity = BSLogic::ClampSetting(S.MouseSensitivity, 0.1f, 3.f, 1.f);
	S.GamepadSensitivity = BSLogic::ClampSetting(S.GamepadSensitivity, 0.1f, 3.f, 1.f);
	S.Upscaler = static_cast<EBSUpscaler>(BSLogic::ResolveUpscaler(static_cast<BSLogic::Upscaler>(S.Upscaler), GetUpscalerSupport()));
	S.bFrameGeneration &= IsFrameGenerationSupported();
	S.bRayTracing &= IsRayTracingSupported();
	S.Preset = static_cast<EBSQualityPreset>(BSLogic::DetectPreset(ToLevels(S), IsRayTracingSupported()));
}

BSLogic::GraphicsLevels UBSSettingsSubsystem::ToLevels(const FBSUserSettings& S)
{
	return { S.ViewDistance, S.Textures, S.Shadows, S.Reflections, S.GlobalIllumination, S.Effects, S.Foliage, S.AntiAliasing, S.Fog, S.bLumen, S.bRayTracing, S.RenderScale };
}

void UBSSettingsSubsystem::FromLevels(const BSLogic::GraphicsLevels& L, FBSUserSettings& S)
{
	S.ViewDistance = L.ViewDistance;
	S.Textures = L.Textures;
	S.Shadows = L.Shadows;
	S.Reflections = L.Reflections;
	S.GlobalIllumination = L.GlobalIllumination;
	S.Effects = L.Effects;
	S.Foliage = L.Foliage;
	S.AntiAliasing = L.AntiAliasing;
	S.Fog = L.Fog;
	S.bLumen = L.bLumen;
	S.bRayTracing = L.bRayTracing;
	S.RenderScale = L.RenderScale;
}

void UBSSettingsSubsystem::Set(const FBSUserSettings& NewSettings)
{
	const FBSUserSettings Old = Settings;
	Settings = NewSettings;
	Sanitise(Settings);

	// Scalability is expensive to re-apply; a volume slider must not touch it.
	const auto Graphics = [](const FBSUserSettings& S)
	{
		return MakeTuple(S.bVSync, S.FrameLimit, S.bMotionBlur, S.bDepthOfField, S.ChromaticAberration > 0.f, S.Gamma, S.Upscaler, S.bFrameGeneration);
	};
	if (!(ToLevels(Old) == ToLevels(Settings)) || !(Graphics(Old) == Graphics(Settings)))
	{
		ApplyGraphics();
		ApplyUpscaler();
	}
	ApplyAudio();
	ApplyAccessibility();
	ApplyToWorld(GetGameInstance()->GetWorld());
	BSLoc::SetLanguage(Settings.Language);
	OnSettingsChanged.Broadcast();
}

void UBSSettingsSubsystem::ApplyPreset(EBSQualityPreset Preset)
{
	if (Preset == EBSQualityPreset::Custom) { return; }
	FBSUserSettings Next = Settings;
	FromLevels(BSLogic::PresetLevels(static_cast<BSLogic::QualityPreset>(Preset), IsRayTracingSupported()), Next);
	Set(Next);
}

void UBSSettingsSubsystem::ResetToDefaults()
{
	FBSUserSettings Defaults;
	Defaults.Language = Settings.Language;
	Set(Defaults);
}

void UBSSettingsSubsystem::Apply()
{
	ApplyGraphics();
	ApplyUpscaler();
	ApplyAudio();
	ApplyAccessibility();
	ApplyToWorld(GetGameInstance()->GetWorld());
	BSLoc::SetLanguage(Settings.Language);
	OnSettingsChanged.Broadcast();
}

void UBSSettingsSubsystem::Save()
{
	SaveConfig();
	if (UGameUserSettings* Engine = EngineSettings()) { Engine->SaveSettings(); }
}

void UBSSettingsSubsystem::ApplyGraphics() const
{
	if (UGameUserSettings* Engine = EngineSettings())
	{
		Engine->SetViewDistanceQuality(Settings.ViewDistance);
		Engine->SetTextureQuality(Settings.Textures);
		Engine->SetShadowQuality(Settings.Shadows);
		Engine->SetReflectionQuality(Settings.Reflections);
		Engine->SetGlobalIlluminationQuality(Settings.GlobalIllumination);
		Engine->SetVisualEffectQuality(Settings.Effects);
		Engine->SetPostProcessingQuality(Settings.Effects);
		Engine->SetShadingQuality(Settings.Effects);
		Engine->SetFoliageQuality(Settings.Foliage);
		Engine->SetAntiAliasingQuality(Settings.AntiAliasing);
		Engine->SetResolutionScaleValueEx(static_cast<float>(Settings.RenderScale));
		Engine->SetVSyncEnabled(Settings.bVSync);
		Engine->SetFrameRateLimit(static_cast<float>(Settings.FrameLimit));
		Engine->ApplyNonResolutionSettings();
	}

	SetCVar(TEXT("r.DynamicGlobalIlluminationMethod"), Settings.bLumen ? 1.f : 2.f);  // Lumen / screen space
	SetCVar(TEXT("r.ReflectionMethod"), Settings.bLumen ? 1.f : 2.f);
	SetCVar(TEXT("r.RayTracing.Enable"), Settings.bRayTracing ? 1.f : 0.f); // Compiled in, idle until asked for.
	SetCVar(TEXT("r.Lumen.HardwareRayTracing"), Settings.bRayTracing ? 1.f : 0.f);

	static constexpr float FogPixels[] = { 16.f, 16.f, 12.f, 8.f, 4.f };
	static constexpr float FogSlices[] = { 48.f, 64.f, 96.f, 128.f, 192.f };
	SetCVar(TEXT("r.VolumetricFog"), Settings.Fog > 0 ? 1.f : 0.f);
	SetCVar(TEXT("r.VolumetricFog.GridPixelSize"), FogPixels[Settings.Fog]);
	SetCVar(TEXT("r.VolumetricFog.GridSizeZ"), FogSlices[Settings.Fog]);

	const float EffectLevel = static_cast<float>(FMath::Clamp(Settings.Effects, 1, 4));
	SetCVar(TEXT("r.MotionBlurQuality"), Settings.bMotionBlur ? EffectLevel : 0.f);
	SetCVar(TEXT("r.DepthOfFieldQuality"), Settings.bDepthOfField ? FMath::Min(EffectLevel, 4.f) : 0.f);
	SetCVar(TEXT("r.SceneColorFringeQuality"), Settings.ChromaticAberration > 0.f ? 1.f : 0.f);

	if (GEngine) { GEngine->DisplayGamma = Settings.Gamma; }
}

BSLogic::UpscalerSupport UBSSettingsSubsystem::GetUpscalerSupport()
{
	// A vendor plugin registers its console variables only when it is present in the build.
	BSLogic::UpscalerSupport Support;
	Support.bDLSS = HasAny({ TEXT("r.NGX.DLSS.Enable") });
	Support.bFSR = HasAny({ TEXT("r.FidelityFX.FSR.Enabled"), TEXT("r.FidelityFX.FSR4.Enabled"), TEXT("r.FidelityFX.FSR3.Enabled") }); // VERIFY-UE58: names depend on the plugin release.
	Support.bXeSS = HasAny({ TEXT("r.XeSS.Enabled") });
	return Support;
}

bool UBSSettingsSubsystem::IsFrameGenerationSupported()
{
	return HasAny({ TEXT("r.Streamline.DLSSG.Enable"), TEXT("r.FidelityFX.FI.Enabled"), TEXT("r.XeFG.Enabled") });
}

bool UBSSettingsSubsystem::IsRayTracingSupported()
{
	const IConsoleVariable* Project = FindCVar(TEXT("r.RayTracing"));
	return GRHISupportsRayTracing && Project && Project->GetInt() != 0; // VERIFY-UE58: global may have moved into GRHIGlobals.RayTracing.
}

void UBSSettingsSubsystem::ApplyUpscaler() const
{
	const EBSUpscaler Kind = Settings.Upscaler;
	SetCVar(TEXT("r.NGX.DLSS.Enable"), Kind == EBSUpscaler::DLSS ? 1.f : 0.f);
	for (const TCHAR* Name : { TEXT("r.FidelityFX.FSR.Enabled"), TEXT("r.FidelityFX.FSR4.Enabled"), TEXT("r.FidelityFX.FSR3.Enabled") })
	{
		SetCVar(Name, Kind == EBSUpscaler::FSR ? 1.f : 0.f);
	}
	SetCVar(TEXT("r.XeSS.Enabled"), Kind == EBSUpscaler::XeSS ? 1.f : 0.f);

	// 1 FXAA, 2 TAA, 4 TSR. Vendor upscalers replace the temporal pass, so they need a temporal method.
	const float Method = Kind == EBSUpscaler::TSR ? 4.f : Kind != EBSUpscaler::None || Settings.AntiAliasing > 0 ? 2.f : 1.f;
	SetCVar(TEXT("r.AntiAliasingMethod"), Method);

	const float FrameGen = Settings.bFrameGeneration ? 1.f : 0.f;
	SetCVar(TEXT("r.Streamline.DLSSG.Enable"), Kind == EBSUpscaler::DLSS ? FrameGen : 0.f);
	SetCVar(TEXT("r.FidelityFX.FI.Enabled"), Kind == EBSUpscaler::FSR ? FrameGen : 0.f);
	SetCVar(TEXT("r.XeFG.Enabled"), Kind == EBSUpscaler::XeSS ? FrameGen : 0.f);
}

void UBSSettingsSubsystem::ApplyAudio()
{
	if (UBSAudioSubsystem* Audio = GetGameInstance()->GetSubsystem<UBSAudioSubsystem>())
	{
		for (int32 I = 0; I < Settings.Volumes.Num(); ++I)
		{
			Audio->SetBusVolume(static_cast<EBSSoundBus>(I), BSLogic::VolumeToGain(Settings.MasterVolume) * BSLogic::VolumeToGain(Settings.Volumes[I]));
		}
	}

	if (!GetGameInstance()->GetWorld()) { return; } // Needs an audio device; Apply runs again when a world starts.
	if (Settings.DynamicRange == EBSDynamicRange::Full)
	{
		if (bCompressorAdded) { UAudioMixerBlueprintLibrary::RemoveMasterSubmixEffect(GetGameInstance(), NightCompressor); }
		bCompressorAdded = false;
		return;
	}

	if (!NightCompressor) { NightCompressor = NewObject<USubmixEffectDynamicsProcessorPreset>(this); }
	const bool bNight = Settings.DynamicRange == EBSDynamicRange::Night;
	FSubmixEffectDynamicsProcessorSettings Compressor;
	Compressor.DynamicsProcessorType = ESubmixEffectDynamicsProcessorType::Compressor;
	Compressor.AttackTimeMsec = 8.f;
	Compressor.ReleaseTimeMsec = 220.f;
	Compressor.ThresholdDb = bNight ? -34.f : -22.f;
	Compressor.Ratio = bNight ? 6.f : 3.f;
	Compressor.KneeBandwidthDb = 10.f;
	Compressor.OutputGainDb = bNight ? 9.f : 5.f;
	NightCompressor->SetSettings(Compressor);
	if (!bCompressorAdded)
	{
		UAudioMixerBlueprintLibrary::AddMasterSubmixEffect(GetGameInstance(), NightCompressor); // VERIFY-UE58
		bCompressorAdded = true;
	}
}

void UBSSettingsSubsystem::ApplyAccessibility() const
{
	EColorVisionDeficiency Type = EColorVisionDeficiency::NormalVision;
	switch (Settings.ColorBlindMode)
	{
	case EBSColorBlindMode::Deuteranope: Type = EColorVisionDeficiency::Deuteranope; break;
	case EBSColorBlindMode::Protanope:   Type = EColorVisionDeficiency::Protanope; break;
	case EBSColorBlindMode::Tritanope:   Type = EColorVisionDeficiency::Tritanope; break;
	default: break;
	}
	UWidgetBlueprintLibrary::SetColorVisionDeficiencyType(Type, Type == EColorVisionDeficiency::NormalVision ? 0.f : 1.f, true, false);
}

APostProcessVolume* UBSSettingsSubsystem::FindOrSpawnVolume(UWorld* World, FName Tag)
{
	for (TActorIterator<APostProcessVolume> It(World); It; ++It)
	{
		if (It->ActorHasTag(Tag)) { return *It; }
	}
	FActorSpawnParameters Params;
	Params.ObjectFlags |= RF_Transient;
	APostProcessVolume* Volume = World->SpawnActor<APostProcessVolume>(FVector::ZeroVector, FRotator::ZeroRotator, Params);
	if (Volume)
	{
		Volume->Tags.Add(Tag);
		Volume->bUnbound = true;
		Volume->Priority = 1000.f;
	}
	return Volume;
}

void UBSSettingsSubsystem::ApplyToWorld(UWorld* World)
{
	if (!World || !World->IsGameWorld() || !World->AreActorsInitialized()) { return; }

	// Overriding to zero with weight (1 - user) scales whatever the map authored instead of replacing it.
	if (APostProcessVolume* Grain = FindOrSpawnVolume(World, GrainVolumeTag))
	{
		Grain->Settings.bOverride_FilmGrainIntensity = true;
		Grain->Settings.FilmGrainIntensity = 0.f;
		Grain->BlendWeight = 1.f - Settings.FilmGrain;
	}
	if (APostProcessVolume* Fringe = FindOrSpawnVolume(World, FringeVolumeTag))
	{
		Fringe->Settings.bOverride_SceneFringeIntensity = true;
		Fringe->Settings.SceneFringeIntensity = 0.f;
		Fringe->BlendWeight = 1.f - Settings.ChromaticAberration;
	}
	if (APostProcessVolume* Light = FindOrSpawnVolume(World, BrightnessVolumeTag))
	{
		Light->Settings.bOverride_ColorGamma = true;
		Light->Settings.ColorGamma = FVector4(1.0, 1.0, 1.0, Settings.Brightness);
		Light->BlendWeight = FMath::IsNearlyEqual(Settings.Brightness, 1.f) ? 0.f : 1.f;
	}

	if (APlayerController* Controller = World->GetFirstPlayerController()) { Controller->bForceFeedbackEnabled = Settings.bVibration; }
}

void UBSSettingsSubsystem::ApplyVideoMode(FIntPoint Resolution, int32 WindowMode)
{
	if (UGameUserSettings* Engine = EngineSettings())
	{
		Engine->SetScreenResolution(Resolution);
		Engine->SetFullscreenMode(EWindowMode::ConvertIntToWindowMode(WindowMode));
		Engine->ApplyResolutionSettings(false);
	}
}

void UBSSettingsSubsystem::ConfirmVideoMode()
{
	if (UGameUserSettings* Engine = EngineSettings())
	{
		Engine->ConfirmVideoMode();
		Engine->SaveSettings();
	}
}

void UBSSettingsSubsystem::RevertVideoMode()
{
	if (UGameUserSettings* Engine = EngineSettings())
	{
		Engine->RevertVideoMode();
		Engine->ApplyResolutionSettings(false);
	}
}

FIntPoint UBSSettingsSubsystem::GetResolution() const
{
	const UGameUserSettings* Engine = EngineSettings();
	return Engine ? Engine->GetScreenResolution() : FIntPoint(1920, 1080);
}

int32 UBSSettingsSubsystem::GetWindowMode() const
{
	const UGameUserSettings* Engine = EngineSettings();
	return Engine ? static_cast<int32>(Engine->GetFullscreenMode()) : 1;
}

TArray<FIntPoint> UBSSettingsSubsystem::GetSupportedResolutions() const
{
	TArray<FIntPoint> Out;
	UKismetSystemLibrary::GetSupportedFullscreenResolutions(Out);
	Out.RemoveAll([](const FIntPoint& R) { return R.X < 1280 || R.Y < 720; });
	Out.AddUnique(GetResolution());
	Out.Sort([](const FIntPoint& A, const FIntPoint& B) { return A.X != B.X ? A.X < B.X : A.Y < B.Y; });
	return Out;
}

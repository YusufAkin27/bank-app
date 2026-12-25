#pragma once

#include "CoreMinimal.h"
#include "Core/BSTypes.h"
#include "Core/Logic/SettingsModel.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "BSSettingsSubsystem.generated.h"

class APostProcessVolume;
class UGameUserSettings;
class USubmixEffectDynamicsProcessorPreset;

/** Same order as BSLogic::QualityPreset. */
UENUM(BlueprintType)
enum class EBSQualityPreset : uint8 { Low, Medium, High, Ultra, Cinematic, Custom };

/** Same order as BSLogic::Upscaler. */
UENUM(BlueprintType)
enum class EBSUpscaler : uint8 { None, TSR, DLSS, FSR, XeSS };

UENUM(BlueprintType)
enum class EBSColorBlindMode : uint8 { Off, Deuteranope, Protanope, Tritanope };

UENUM(BlueprintType)
enum class EBSDynamicRange : uint8 { Full, Living, Night };

USTRUCT(BlueprintType)
struct FBSUserSettings
{
	GENERATED_BODY()

	// Graphics. Groups use 0 low .. 4 cinematic.
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") EBSQualityPreset Preset = EBSQualityPreset::High;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") int32 ViewDistance = 2;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") int32 Textures = 2;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") int32 Shadows = 2;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") int32 Reflections = 2;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") int32 GlobalIllumination = 2;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") int32 Effects = 2;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") int32 Foliage = 2;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") int32 AntiAliasing = 2;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") int32 Fog = 2;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") bool bLumen = true;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") bool bRayTracing = false;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") int32 RenderScale = 85;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") EBSUpscaler Upscaler = EBSUpscaler::TSR;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") bool bFrameGeneration = false;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") bool bVSync = true;
	/** 0 = unlimited. */
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") int32 FrameLimit = 60;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") bool bMotionBlur = true;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") bool bDepthOfField = true;
	/** 0..1 multiplier over what the map asks for. */
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") float FilmGrain = 1.f;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") float ChromaticAberration = 0.5f;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") float Fov = 78.f;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") float Brightness = 1.f;
	UPROPERTY(BlueprintReadWrite, Category = "Graphics") float Gamma = 2.2f;

	// Audio, 0..1 sliders.
	UPROPERTY(BlueprintReadWrite, Category = "Audio") float MasterVolume = 1.f;
	/** Indexed by EBSSoundBus. */
	UPROPERTY(BlueprintReadWrite, Category = "Audio") TArray<float> Volumes = { 0.8f, 1.f, 0.9f, 1.f, 0.8f };
	UPROPERTY(BlueprintReadWrite, Category = "Audio") EBSDynamicRange DynamicRange = EBSDynamicRange::Full;

	// Accessibility and controls.
	UPROPERTY(BlueprintReadWrite, Category = "Accessibility") bool bSubtitles = true;
	UPROPERTY(BlueprintReadWrite, Category = "Accessibility") float SubtitleScale = 1.f;
	UPROPERTY(BlueprintReadWrite, Category = "Accessibility") float HeadBob = 1.f;
	UPROPERTY(BlueprintReadWrite, Category = "Accessibility") float CameraShake = 1.f;
	UPROPERTY(BlueprintReadWrite, Category = "Accessibility") bool bReduceFlashes = false;
	UPROPERTY(BlueprintReadWrite, Category = "Accessibility") EBSColorBlindMode ColorBlindMode = EBSColorBlindMode::Off;
	UPROPERTY(BlueprintReadWrite, Category = "Controls") float MouseSensitivity = 1.f;
	UPROPERTY(BlueprintReadWrite, Category = "Controls") float GamepadSensitivity = 1.f;
	UPROPERTY(BlueprintReadWrite, Category = "Controls") bool bInvertY = false;
	UPROPERTY(BlueprintReadWrite, Category = "Controls") bool bVibration = true;

	/** "tr" / "en"; empty until the first start picks the system language. */
	UPROPERTY(BlueprintReadWrite, Category = "Language") FString Language;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FBSOnSettingsChanged);

/** Player settings. Set() applies immediately, Save() writes them to GameUserSettings.ini. */
UCLASS(Config = GameUserSettings)
class BLINDSPOT_API UBSSettingsSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	const FBSUserSettings& Get() const { return Settings; }
	/** Clamps, stores, applies and notifies. Does not write to disk. */
	void Set(const FBSUserSettings& NewSettings);
	void Apply();
	void Save();
	void ApplyPreset(EBSQualityPreset Preset);
	void ResetToDefaults();

	/** Resolution and window mode live in UGameUserSettings and need confirmation by the player. */
	void ApplyVideoMode(FIntPoint Resolution, int32 WindowMode);
	void ConfirmVideoMode();
	void RevertVideoMode();
	FIntPoint GetResolution() const;
	/** 0 fullscreen, 1 borderless, 2 window. */
	int32 GetWindowMode() const;
	TArray<FIntPoint> GetSupportedResolutions() const;

	/** Called when a world starts: post-process overrides live in the world. */
	void ApplyToWorld(UWorld* World);

	static bool IsRayTracingSupported();
	static BSLogic::UpscalerSupport GetUpscalerSupport();
	static bool IsFrameGenerationSupported();

	UPROPERTY(BlueprintAssignable, Category = "BlindSpot") FBSOnSettingsChanged OnSettingsChanged;

private:
	static void Sanitise(FBSUserSettings& S);
	static BSLogic::GraphicsLevels ToLevels(const FBSUserSettings& S);
	static void FromLevels(const BSLogic::GraphicsLevels& L, FBSUserSettings& S);
	static UGameUserSettings* EngineSettings();

	void ApplyGraphics() const;
	void ApplyUpscaler() const;
	void ApplyAudio();
	void ApplyAccessibility() const;
	static APostProcessVolume* FindOrSpawnVolume(UWorld* World, FName Tag);

	UPROPERTY(Config) FBSUserSettings Settings;
	UPROPERTY(Transient) TObjectPtr<USubmixEffectDynamicsProcessorPreset> NightCompressor;
	bool bCompressorAdded = false;
};

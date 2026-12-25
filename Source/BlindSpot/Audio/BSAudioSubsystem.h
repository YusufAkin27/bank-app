// All sound goes through here: cue lookup, voices, occlusion, room reverb, area ambience, bus volumes, captions.
#pragma once

#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Core/BSTypes.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "BSAudioSubsystem.generated.h"

class ABSDoorActor;
class UAudioComponent;
class UDataTable;
class UPhysicalMaterial;
class UReverbEffect;
class USceneComponent;
class USoundBase;
struct FSoundAttenuationSettings;
struct FStreamableHandle;

/** One playing sound. */
USTRUCT()
struct FBSVoice
{
	GENERATED_BODY()
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Component;
	FName Cue;
	EBSSoundBus Bus = EBSSoundBus::Effects;
	/** Row volume times the caller's scale. */
	float BaseVolume = 1.f;
	float BasePitch = 1.f;
	/** The volume last written by the subsystem; a different value on the component means the owner changed it. */
	float LastWritten = 1.f;
	/** What the owner saw when he got the component; his later changes are relative to it. */
	float HandedOut = 1.f;
	float OwnerScale = 1.f;
	/** 1 = free line, 0 = fully blocked. */
	float Openness = 1.f;
	float OpennessTarget = 1.f;
	float Falloff = 0.f;
	double StartTime = 0.0;
	bool bOcclusion = false;
	/** Named 2D loop started by StartLoop. */
	bool bNamedLoop = false;
	/** Part of the area bed. */
	bool bBed = false;
	bool bStopping = false;
	/** Never handed to a caller, so the component can be used again. */
	bool bPooled = false;
};

UCLASS()
class BLINDSPOT_API UBSAudioSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()
public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	// --- cues ------------------------------------------------------------------------------------------------
	void PlayCue2D(FName Cue, float VolumeScale = 1.f);
	/** Null when the cue is unknown or has no sound. The component is destroyed when a one-shot ends: keep weak pointers. */
	UAudioComponent* PlayCueAt(FName Cue, FVector Location, float VolumeScale = 1.f);
	UAudioComponent* PlayCueAttached(FName Cue, USceneComponent* Parent);
	void PlayFootstep(EBSSurface Surface, FVector Location, bool bRun, bool bCrouch);
	void PlayImpact(EBSSurface Surface, FVector Location, float Strength01);
	/** 2D loop by name; a second call with the same cue does nothing. */
	void StartLoop(FName Cue, float FadeIn);
	void StopLoop(FName Cue, float FadeOut);
	bool IsLoopPlaying(FName Cue) const;
	/** Fades out and forgets a component returned by PlayCueAt / PlayCueAttached. */
	void StopComponent(UAudioComponent* Component, float FadeOut);
	bool HasCue(FName Cue) const;
	/** Length of a one-shot in seconds; 0 for loops and unknown cues. */
	float GetCueDuration(FName Cue);

	// --- world -----------------------------------------------------------------------------------------------
	/** Cross-fades the area bed, room reverb and noise masking. */
	void SetAmbience(FName AreaId);
	FName GetAmbience() const { return Area; }
	void SetBusVolume(EBSSoundBus Bus, float Volume);
	float GetBusVolume(EBSSoundBus Bus) const;
	/** Holds the ambience at Level (0..1) for some seconds; the silence before something. */
	void DuckAmbience(float Level, float Seconds);
	/** 0..1, from Reality Stability: the area bed drifts out of tune. */
	void SetDistortion(float InDistortion) { Distortion = FMath::Clamp(InDistortion, 0.f, 1.f); }

	/** DefaultEngine.ini lists the physical surfaces in the order of EBSSurface. */
	static EBSSurface SurfaceFromPhysMat(const UPhysicalMaterial* Material);

	/** 1 = free, 0 = blocked. Walls, doors by opening angle, and the way around through an open door. */
	float ComputeOpenness(const FVector& Source) const;

private:
	struct FPlayOptions
	{
		const FVector* Location = nullptr;
		USceneComponent* Parent = nullptr;
		float VolumeScale = 1.f;
		float FadeIn = 0.f;
		/** Level of the component's own fader. */
		float FadeLevel = 1.f;
		float StartAt = 0.f;
		bool bNamedLoop = false;
		bool bBed = false;
		bool bPooled = false;
	};

	bool Update(float DeltaTime);
	void UpdateFacts(float DeltaTime);
	void UpdateScatter(float DeltaTime);
	const FBSAudioCueRow* FindRow(FName Cue) const;
	USoundBase* PickSound(FName Cue, const FBSAudioCueRow& Row);
	UAudioComponent* Play(FName Cue, const FPlayOptions& Options);
	UAudioComponent* AcquireComponent(UWorld& World, bool bPooled);
	void ReleaseVoice(int32 Index);
	float ComputeGain(const FBSVoice& Voice) const;
	void WriteVoice(FBSVoice& Voice) const;
	static void BuildAttenuation(const FBSAudioCueRow& Row, FSoundAttenuationSettings& Out);
	void ApplyReverb(FName AreaId);
	void ScheduleCaption(const FBSAudioCueRow& Row, const USoundBase* Sound, const FVector* Location);
	bool GetListener(FVector& OutLocation) const;
	void HandleWorldCleanup(UWorld* World, bool bSessionEnded, bool bCleanupResources);
	void WarnOnce(FName Cue, const TCHAR* What) const;

	UPROPERTY(Transient) TObjectPtr<UDataTable> Table;
	UPROPERTY(Transient) TArray<FBSVoice> Voices;
	/** Idle components of the current world. */
	UPROPERTY(Transient) TArray<TObjectPtr<UAudioComponent>> Pool;
	/** Keeps every used sound in memory. */
	UPROPERTY(Transient) TMap<FName, TObjectPtr<USoundBase>> Loaded;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<UReverbEffect>> Reverbs;

	TSharedPtr<FStreamableHandle> Preload;
	FTSTicker::FDelegateHandle Ticker;
	FDelegateHandle CleanupHandle;
	TMap<FName, int32> LastVariation;
	TMap<FName, double> LastImpact;
	mutable TSet<FName> Warned;
	TArray<TWeakObjectPtr<ABSDoorActor>> Doors;
	double DoorsRefreshed = -100.0;
	float BusVolumes[5] = { 0.8f, 1.f, 0.9f, 1.f, 0.8f };
	FName Area;
	float DuckLevel = 1.f;
	float DuckLeft = 0.f;
	float DuckCurrent = 1.f;
	float Distortion = 0.f;
	float ScatterLeft = 20.f;
	int32 OcclusionCursor = 0;

	struct FCaption
	{
		FName Key;
		double Time = 0.0;
		float Seconds = 0.f;
	};
	TArray<FCaption> Captions;
};

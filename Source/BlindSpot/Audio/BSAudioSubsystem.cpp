#include "Audio/BSAudioSubsystem.h"

#include "AI/BSNoiseSystem.h"
#include "CollisionQueryParams.h"
#include "Components/AudioComponent.h"
#include "Core/BSProjectSettings.h"
#include "Engine/AssetManager.h"
#include "Engine/DataTable.h"
#include "Engine/GameInstance.h"
#include "Engine/StreamableManager.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "Interaction/BSDoorActor.h"
#include "Kismet/GameplayStatics.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Sound/ReverbEffect.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundWave.h"
#include "UI/BSLocalization.h"
#include "UI/BSUISubsystem.h"

DEFINE_LOG_CATEGORY_STATIC(LogBSAudio, Log, All);

namespace
{
	constexpr float GUpdateInterval = 0.05f;
	constexpr int32 GMaxPool = 24;
	constexpr int32 GMaxVoices = 72;
	/** Voices whose occlusion is traced per update. */
	constexpr int32 GOcclusionPerUpdate = 4;
	constexpr float GOccludedVolume = 0.28f;
	constexpr float GOccludedHz = 520.f;
	constexpr float GOpenHz = 20000.f;
	const TCHAR* const GReverbTag = TEXT("BSRoom");

	struct FBSBedLayer
	{
		const TCHAR* Cue;
		float Volume;
	};

	enum class EBSRoom : uint8 { Outdoor, Forest, SmallWood, Hall, Corridor, Tiled, Machine };

	struct FBSAreaSound
	{
		const TCHAR* Area;
		FBSBedLayer Layers[3];
		EBSRoom Room;
		/** How strongly the bed covers small noises for the creature. */
		float Masking;
		/** Mean pause between distant one-shots: 0 = none. */
		float ScatterInterval;
		bool bInterior;
	};

	const FBSAreaSound GAreas[] =
	{
		// Not a volume: used while the player sits in the car.
		{ TEXT("CarInterior"),    { { TEXT("Amb_CarInterior"), 1.f },   { TEXT("Amb_Rain"), 0.18f },         { nullptr, 0.f } },                EBSRoom::SmallWood, 0.6f,  0.f,  true },
		{ TEXT("Road"),           { { TEXT("Amb_Rain"), 1.f },          { TEXT("Amb_Wind"), 0.6f },          { nullptr, 0.f } },                EBSRoom::Outdoor,   0.85f, 0.f,  false },
		{ TEXT("ForestPath"),     { { TEXT("Amb_Rain"), 0.7f },         { TEXT("Amb_Forest"), 1.f },         { TEXT("Amb_Wind"), 0.5f } },      EBSRoom::Forest,    0.7f,  0.f,  false },
		{ TEXT("Yard"),           { { TEXT("Amb_Rain"), 0.95f },        { TEXT("Amb_Wind"), 0.9f },          { nullptr, 0.f } },                EBSRoom::Outdoor,   0.8f,  0.f,  false },
		{ TEXT("GuardBooth"),     { { TEXT("Amb_RainInterior"), 1.f },  { TEXT("Amb_Wind"), 0.2f },          { nullptr, 0.f } },                EBSRoom::SmallWood, 0.5f,  0.f,  true },
		{ TEXT("Lobby"),          { { TEXT("Amb_HospitalTone"), 1.f },  { TEXT("Amb_RainInterior"), 0.45f }, { nullptr, 0.f } },                EBSRoom::Hall,      0.15f, 34.f, true },
		{ TEXT("SecurityRoom"),   { { TEXT("Amb_HospitalTone"), 0.7f }, { TEXT("Amb_RainInterior"), 0.25f }, { TEXT("Amb_Electric"), 0.35f } }, EBSRoom::SmallWood, 0.15f, 48.f, true },
		{ TEXT("WardCorridor"),   { { TEXT("Amb_HospitalTone"), 1.f },  { TEXT("Amb_RainInterior"), 0.8f },  { nullptr, 0.f } },                EBSRoom::Corridor,  0.25f, 26.f, true },
		{ TEXT("PatientRoom"),    { { TEXT("Amb_HospitalTone"), 0.7f }, { TEXT("Amb_RainInterior"), 0.6f },  { nullptr, 0.f } },                EBSRoom::Tiled,     0.2f,  38.f, true },
		{ TEXT("ElectricalRoom"), { { TEXT("Amb_HospitalTone"), 0.6f }, { TEXT("Amb_Electric"), 0.8f },      { nullptr, 0.f } },                EBSRoom::Machine,   0.35f, 40.f, true }
	};

	const FBSAreaSound* FindArea(FName AreaId)
	{
		for (const FBSAreaSound& Entry : GAreas)
		{
			if (AreaId == FName(Entry.Area))
			{
				return &Entry;
			}
		}
		return nullptr;
	}

	const TCHAR* const GScatterCues[] = { TEXT("Amb_BuildingSettle"), TEXT("Amb_WoodCreak"), TEXT("Amb_DistantDoor") };

	struct FBSReverbValues
	{
		float Gain, GainHF, Decay, DecayHF, Reflections, ReflectionsDelay, Late, LateDelay;
	};

	FBSReverbValues ReverbOf(EBSRoom Room)
	{
		switch (Room)
		{
		case EBSRoom::Outdoor:   return { 0.10f, 0.35f, 1.40f, 0.40f, 0.02f, 0.090f, 0.20f, 0.080f };
		case EBSRoom::Forest:    return { 0.12f, 0.25f, 1.10f, 0.35f, 0.03f, 0.120f, 0.25f, 0.070f };
		case EBSRoom::SmallWood: return { 0.22f, 0.55f, 0.45f, 0.60f, 0.25f, 0.004f, 0.70f, 0.008f };
		case EBSRoom::Hall:      return { 0.32f, 0.60f, 2.60f, 0.65f, 0.12f, 0.022f, 1.00f, 0.030f };
		case EBSRoom::Corridor:  return { 0.34f, 0.65f, 2.10f, 0.75f, 0.22f, 0.011f, 1.10f, 0.018f };
		case EBSRoom::Tiled:     return { 0.30f, 0.70f, 0.95f, 0.80f, 0.30f, 0.006f, 0.95f, 0.010f };
		case EBSRoom::Machine:   return { 0.28f, 0.60f, 1.20f, 0.90f, 0.30f, 0.007f, 0.90f, 0.011f };
		}
		return { 0.2f, 0.5f, 1.f, 0.6f, 0.1f, 0.01f, 0.8f, 0.01f };
	}

	FName StepCue(EBSSurface Surface)
	{
		switch (Surface)
		{
		case EBSSurface::Tile:   return TEXT("Step_Tile");
		case EBSSurface::Wood:   return TEXT("Step_Wood");
		case EBSSurface::Metal:  return TEXT("Step_Metal");
		case EBSSurface::Water:  return TEXT("Step_Water");
		case EBSSurface::Mud:    return TEXT("Step_Mud");
		case EBSSurface::Glass:  return TEXT("Step_Glass");
		case EBSSurface::Fabric: return TEXT("Step_Fabric");
		case EBSSurface::Dirt:   return TEXT("Step_Dirt");
		default:                 return TEXT("Step_Concrete");
		}
	}

	FName ImpactCue(EBSSurface Surface)
	{
		switch (Surface)
		{
		case EBSSurface::Wood:   return TEXT("Impact_Wood");
		case EBSSurface::Metal:  return TEXT("Impact_Metal");
		case EBSSurface::Glass:  return TEXT("Impact_Glass");
		case EBSSurface::Fabric:
		case EBSSurface::Mud:
		case EBSSurface::Dirt:   return TEXT("Impact_Fabric");
		default:                 return TEXT("Impact_Concrete");
		}
	}
}

// ------------------------------------------------------------------------------------------- lifecycle

void UBSAudioSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Table = UBSProjectSettings::Get()->AudioCueTable.LoadSynchronous();
	if (Table && Table->GetRowStruct() == FBSAudioCueRow::StaticStruct())
	{
		// Everything is loaded in the background; a cue asked for earlier is loaded on the spot.
		TArray<FSoftObjectPath> Paths;
		Table->ForeachRow<FBSAudioCueRow>(TEXT("BSAudioPreload"), [&Paths](const FName&, const FBSAudioCueRow& Row)
		{
			for (const TSoftObjectPtr<USoundBase>& Sound : Row.Sounds)
			{
				if (!Sound.IsNull())
				{
					Paths.AddUnique(Sound.ToSoftObjectPath());
				}
			}
		});
		if (Paths.Num() > 0)
		{
			Preload = UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(Paths));
		}
	}
	else
	{
		UE_LOG(LogBSAudio, Warning, TEXT("DT_AudioCues is missing or has another row type: the game is silent."));
		Table = nullptr;
	}
	CleanupHandle = FWorldDelegates::OnWorldCleanup.AddUObject(this, &UBSAudioSubsystem::HandleWorldCleanup);
	Ticker = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &UBSAudioSubsystem::Update), GUpdateInterval);
}

void UBSAudioSubsystem::Deinitialize()
{
	FTSTicker::GetCoreTicker().RemoveTicker(Ticker);
	FWorldDelegates::OnWorldCleanup.Remove(CleanupHandle);
	Preload.Reset();
	Voices.Reset();
	Pool.Reset();
	Super::Deinitialize();
}

void UBSAudioSubsystem::HandleWorldCleanup(UWorld* World, bool /*bSessionEnded*/, bool /*bCleanupResources*/)
{
	if (!World || World->GetGameInstance() != GetGameInstance())
	{
		return;
	}
	for (FBSVoice& Voice : Voices)
	{
		if (IsValid(Voice.Component))
		{
			Voice.Component->Stop();
		}
	}
	Voices.Reset();
	Pool.Reset();
	Doors.Reset();
	Captions.Reset();
	LastImpact.Reset();
	DoorsRefreshed = -100.0;
	Area = NAME_None;
	DuckLeft = 0.f;
	DuckCurrent = DuckLevel = 1.f;
}

void UBSAudioSubsystem::WarnOnce(FName Cue, const TCHAR* What) const
{
	bool bKnown = false;
	Warned.Add(Cue, &bKnown);
	if (!bKnown)
	{
		UE_LOG(LogBSAudio, Warning, TEXT("'%s': %s."), *Cue.ToString(), What);
	}
}

// ------------------------------------------------------------------------------------------- lookup

const FBSAudioCueRow* UBSAudioSubsystem::FindRow(FName Cue) const
{
	return Table && !Cue.IsNone() ? Table->FindRow<FBSAudioCueRow>(Cue, TEXT("BSAudio"), false) : nullptr;
}

bool UBSAudioSubsystem::HasCue(FName Cue) const
{
	const FBSAudioCueRow* Row = FindRow(Cue);
	return Row && Row->Sounds.Num() > 0;
}

USoundBase* UBSAudioSubsystem::PickSound(FName Cue, const FBSAudioCueRow& Row)
{
	if (Row.Sounds.IsEmpty())
	{
		WarnOnce(Cue, TEXT("no sounds in DT_AudioCues"));
		return nullptr;
	}
	int32 Index = 0;
	if (Row.Sounds.Num() > 1)
	{
		// Never the same variation twice in a row.
		const int32 Last = LastVariation.FindRef(Cue);
		Index = (Last + 1 + FMath::RandRange(0, Row.Sounds.Num() - 2)) % Row.Sounds.Num();
		LastVariation.Add(Cue, Index);
	}
	const FName Key(*Row.Sounds[Index].ToString());
	if (const TObjectPtr<USoundBase>* Known = Loaded.Find(Key))
	{
		return *Known;
	}
	USoundBase* Sound = Row.Sounds[Index].LoadSynchronous();
	if (!Sound)
	{
		WarnOnce(Cue, TEXT("sound asset missing"));
		return nullptr;
	}
	// The table is the authority on looping, whatever the import settings were.
	if (USoundWave* Wave = Cast<USoundWave>(Sound))
	{
		Wave->bLooping = Row.bLoop;
	}
	Loaded.Add(Key, Sound);
	return Sound;
}

float UBSAudioSubsystem::GetCueDuration(FName Cue)
{
	const FBSAudioCueRow* Row = FindRow(Cue);
	USoundBase* Sound = Row && !Row->bLoop ? PickSound(Cue, *Row) : nullptr;
	return Sound ? Sound->GetDuration() : 0.f;
}

EBSSurface UBSAudioSubsystem::SurfaceFromPhysMat(const UPhysicalMaterial* Material)
{
	const int32 Type = Material ? static_cast<int32>(Material->SurfaceType.GetValue()) : 0;
	return Type >= 0 && Type <= static_cast<int32>(EBSSurface::Dirt) ? static_cast<EBSSurface>(Type) : EBSSurface::Default;
}

// ------------------------------------------------------------------------------------------- playing

void UBSAudioSubsystem::BuildAttenuation(const FBSAudioCueRow& Row, FSoundAttenuationSettings& Out)
{
	const float Falloff = FMath::Max(200.f, Row.FalloffDistance);
	Out.bAttenuate = true;
	Out.bSpatialize = true;
	Out.AttenuationShape = EAttenuationShape::Sphere;
	Out.AttenuationShapeExtents = FVector(FMath::Clamp(Falloff * 0.06f, 40.f, 250.f), 0.0, 0.0);
	Out.FalloffDistance = Falloff;
	Out.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
	Out.dBAttenuationAtMax = -54.f;
	// Air and rooms swallow the highs first.
	Out.bAttenuateWithLPF = true;
	Out.LPFRadiusMin = Falloff * 0.25f;
	Out.LPFRadiusMax = Falloff;
	Out.LPFFrequencyAtMin = 20000.f;
	Out.LPFFrequencyAtMax = 2600.f;
	Out.bEnableReverbSend = true;
	Out.ReverbSendMethod = EReverbSendMethod::Linear;
	Out.ReverbWetLevelMin = 0.18f;
	Out.ReverbWetLevelMax = 0.75f;
	Out.ReverbDistanceMin = 150.f;
	Out.ReverbDistanceMax = FMath::Clamp(Falloff, 200.f, 2500.f);
}

UAudioComponent* UBSAudioSubsystem::AcquireComponent(UWorld& World, bool bPooled)
{
	while (bPooled && Pool.Num() > 0)
	{
		UAudioComponent* Idle = Pool.Pop();
		if (IsValid(Idle) && Idle->GetWorld() == &World)
		{
			return Idle;
		}
	}
	UAudioComponent* Component = NewObject<UAudioComponent>(World.GetWorldSettings(), NAME_None, RF_Transient);
	Component->bAutoActivate = false;
	Component->bAutoDestroy = false;
	Component->bStopWhenOwnerDestroyed = true;
	Component->RegisterComponentWithWorld(&World);
	return Component;
}

UAudioComponent* UBSAudioSubsystem::Play(FName Cue, const FPlayOptions& Options)
{
	UWorld* World = GetGameInstance()->GetWorld();
	if (!World || !World->GetWorldSettings() || World->bIsTearingDown || !World->AllowAudioPlayback())
	{
		return nullptr;
	}
	const FBSAudioCueRow* Row = FindRow(Cue);
	if (!Row)
	{
		if (Table && !Cue.IsNone())
		{
			WarnOnce(Cue, TEXT("not in DT_AudioCues"));
		}
		return nullptr;
	}
	USoundBase* Sound = PickSound(Cue, *Row);
	if (!Sound || (Voices.Num() >= GMaxVoices && !Row->bLoop))
	{
		return nullptr;
	}

	const bool b3D = Row->FalloffDistance > 0.f && (Options.Location || Options.Parent);
	UAudioComponent* Component = AcquireComponent(*World, Options.bPooled);
	Component->SetSound(Sound);
	Component->bIsUISound = Row->Bus == EBSSoundBus::UI;
	Component->bAllowSpatialization = b3D;
	Component->bOverrideAttenuation = b3D;
	if (b3D)
	{
		BuildAttenuation(*Row, Component->AttenuationOverrides);
	}
	if (Options.Parent)
	{
		Component->AttachToComponent(Options.Parent, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
	}
	else if (Options.Location)
	{
		Component->SetWorldLocation(*Options.Location);
	}

	FBSVoice Voice;
	Voice.Component = Component;
	Voice.Cue = Cue;
	Voice.Bus = Row->Bus;
	Voice.BaseVolume = FMath::Max(0.f, Row->Volume * Options.VolumeScale);
	Voice.BasePitch = FMath::Max(0.1f, FMath::FRandRange(FMath::Min(Row->PitchMin, Row->PitchMax), FMath::Max(Row->PitchMin, Row->PitchMax)));
	Voice.Falloff = Row->FalloffDistance;
	Voice.StartTime = World->GetTimeSeconds();
	Voice.bOcclusion = b3D && Row->bOcclusion;
	Voice.bNamedLoop = Options.bNamedLoop;
	Voice.bBed = Options.bBed;
	Voice.bPooled = Options.bPooled;
	if (Voice.bOcclusion)
	{
		Voice.Openness = Voice.OpennessTarget = ComputeOpenness(Component->GetComponentLocation());
	}
	Component->SetPitchMultiplier(Voice.BasePitch);
	Component->SetLowPassFilterEnabled(Voice.bOcclusion);
	WriteVoice(Voice);
	Voice.HandedOut = Voice.LastWritten;
	Voices.Add(Voice);

	if (Options.FadeIn > 0.f)
	{
		Component->FadeIn(Options.FadeIn, Options.FadeLevel, Options.StartAt);
	}
	else
	{
		Component->Play(Options.StartAt);
	}
	ScheduleCaption(*Row, Sound, b3D ? Options.Location : nullptr);
	return Component;
}

void UBSAudioSubsystem::PlayCue2D(FName Cue, float VolumeScale)
{
	FPlayOptions Options;
	Options.VolumeScale = VolumeScale;
	Options.bPooled = true;
	Play(Cue, Options);
}

UAudioComponent* UBSAudioSubsystem::PlayCueAt(FName Cue, FVector Location, float VolumeScale)
{
	FPlayOptions Options;
	Options.Location = &Location;
	Options.VolumeScale = VolumeScale;
	return Play(Cue, Options);
}

UAudioComponent* UBSAudioSubsystem::PlayCueAttached(FName Cue, USceneComponent* Parent)
{
	FPlayOptions Options;
	Options.Parent = Parent;
	return Parent ? Play(Cue, Options) : nullptr;
}

void UBSAudioSubsystem::PlayFootstep(EBSSurface Surface, FVector Location, bool bRun, bool bCrouch)
{
	FPlayOptions Options;
	Options.Location = &Location;
	Options.VolumeScale = (bRun ? 1.f : (bCrouch ? 0.3f : 0.62f)) * FMath::FRandRange(0.88f, 1.08f);
	Options.bPooled = true;
	Play(StepCue(Surface), Options);
}

void UBSAudioSubsystem::PlayImpact(EBSSurface Surface, FVector Location, float Strength01)
{
	const UWorld* World = GetGameInstance()->GetWorld();
	const float Strength = FMath::Clamp(Strength01, 0.f, 1.f);
	if (!World || Strength < 0.03f)
	{
		return;
	}
	// A rolling object must not become a machine gun.
	const FName Cue = ImpactCue(Surface);
	const double Now = World->GetTimeSeconds();
	const double* Last = LastImpact.Find(Cue);
	if (Last && Now - *Last < 0.07)
	{
		return;
	}
	LastImpact.Add(Cue, Now);
	FPlayOptions Options;
	Options.Location = &Location;
	Options.VolumeScale = FMath::Pow(Strength, 0.7f);
	Options.bPooled = true;
	Play(Cue, Options);
}

void UBSAudioSubsystem::StartLoop(FName Cue, float FadeIn)
{
	if (IsLoopPlaying(Cue))
	{
		return;
	}
	FPlayOptions Options;
	Options.FadeIn = FMath::Max(0.01f, FadeIn);
	Options.bNamedLoop = true;
	Play(Cue, Options);
}

void UBSAudioSubsystem::StopLoop(FName Cue, float FadeOut)
{
	for (FBSVoice& Voice : Voices)
	{
		if (Voice.bNamedLoop && !Voice.bStopping && Voice.Cue == Cue && IsValid(Voice.Component))
		{
			Voice.bStopping = true;
			Voice.Component->FadeOut(FMath::Max(0.01f, FadeOut), 0.f);
		}
	}
}

bool UBSAudioSubsystem::IsLoopPlaying(FName Cue) const
{
	return Voices.ContainsByPredicate([Cue](const FBSVoice& Voice) { return Voice.bNamedLoop && !Voice.bStopping && Voice.Cue == Cue; });
}

void UBSAudioSubsystem::StopComponent(UAudioComponent* Component, float FadeOut)
{
	if (!IsValid(Component))
	{
		return;
	}
	for (FBSVoice& Voice : Voices)
	{
		if (Voice.Component == Component)
		{
			Voice.bStopping = true;
		}
	}
	if (FadeOut > 0.f)
	{
		Component->FadeOut(FadeOut, 0.f);
	}
	else
	{
		Component->Stop();
	}
}

// ------------------------------------------------------------------------------------------- volumes

void UBSAudioSubsystem::SetBusVolume(EBSSoundBus Bus, float Volume)
{
	BusVolumes[static_cast<int32>(Bus)] = FMath::Clamp(Volume, 0.f, 2.f);
}

float UBSAudioSubsystem::GetBusVolume(EBSSoundBus Bus) const
{
	return BusVolumes[static_cast<int32>(Bus)];
}

void UBSAudioSubsystem::DuckAmbience(float Level, float Seconds)
{
	DuckLevel = FMath::Clamp(Level, 0.f, 1.f);
	DuckLeft = FMath::Max(DuckLeft, Seconds);
}

float UBSAudioSubsystem::ComputeGain(const FBSVoice& Voice) const
{
	float Gain = BusVolumes[static_cast<int32>(Voice.Bus)];
	if (Voice.Bus == EBSSoundBus::Ambience)
	{
		Gain *= DuckCurrent;
	}
	if (Voice.bOcclusion)
	{
		Gain *= FMath::Lerp(GOccludedVolume, 1.f, Voice.Openness);
	}
	return Gain;
}

void UBSAudioSubsystem::WriteVoice(FBSVoice& Voice) const
{
	Voice.LastWritten = Voice.BaseVolume * Voice.OwnerScale * ComputeGain(Voice);
	Voice.Component->SetVolumeMultiplier(Voice.LastWritten);
	if (Voice.bOcclusion)
	{
		// Equal steps in pitch, not in hertz.
		const float Hz = GOccludedHz * FMath::Pow(GOpenHz / GOccludedHz, FMath::Clamp(Voice.Openness, 0.f, 1.f));
		Voice.Component->SetLowPassFilterFrequency(Hz);
	}
}

// ------------------------------------------------------------------------------------------- update

bool UBSAudioSubsystem::Update(float DeltaTime)
{
	const UWorld* World = GetGameInstance() ? GetGameInstance()->GetWorld() : nullptr;
	if (!World || World->bIsTearingDown)
	{
		return true;
	}

	// Duck envelope: down fast, back slowly.
	DuckLeft = FMath::Max(0.f, DuckLeft - DeltaTime);
	const float DuckGoal = DuckLeft > 0.f ? DuckLevel : 1.f;
	DuckCurrent = FMath::FInterpConstantTo(DuckCurrent, DuckGoal, DeltaTime, DuckGoal < DuckCurrent ? 2.5f : 0.35f);

	const double Now = World->GetTimeSeconds();
	const bool bPaused = World->IsPaused();
	for (int32 Index = Voices.Num() - 1; Index >= 0; --Index)
	{
		if (!IsValid(Voices[Index].Component))
		{
			Voices.RemoveAtSwap(Index);
			continue;
		}
		if (!bPaused && !Voices[Index].Component->IsPlaying() && Now - Voices[Index].StartTime > 0.25)
		{
			ReleaseVoice(Index);
			continue;
		}
		FBSVoice& Voice = Voices[Index];
		if (Voice.bStopping)
		{
			continue;
		}
		// The owner changed the volume (door creak by speed): keep that as a factor.
		const float Current = Voice.Component->VolumeMultiplier;
		if (!FMath::IsNearlyEqual(Current, Voice.LastWritten, 0.0005f) && Voice.HandedOut > 0.0001f)
		{
			Voice.OwnerScale = Current / Voice.HandedOut;
		}
		Voice.Openness = FMath::FInterpTo(Voice.Openness, Voice.OpennessTarget, DeltaTime, 6.f);
		WriteVoice(Voice);
		if (Voice.bBed)
		{
			const float Drift = 1.f - 0.055f * Distortion + 0.02f * Distortion * FMath::Sin(static_cast<float>(Now) * 0.37f);
			Voice.Component->SetPitchMultiplier(Voice.BasePitch * Drift);
		}
	}
	UpdateFacts(DeltaTime);
	return true;
}

void UBSAudioSubsystem::ReleaseVoice(int32 Index)
{
	UAudioComponent* Component = Voices[Index].Component;
	const bool bPooled = Voices[Index].bPooled;
	Voices.RemoveAtSwap(Index);
	Component->Stop();
	if (bPooled && Pool.Num() < GMaxPool)
	{
		Pool.Add(Component);
	}
	else
	{
		Component->DestroyComponent();
	}
}

void UBSAudioSubsystem::UpdateFacts(float DeltaTime)
{
	const UWorld* World = GetGameInstance()->GetWorld();
	const double Now = World->GetTimeSeconds();

	if (Now - DoorsRefreshed > 5.0)
	{
		DoorsRefreshed = Now;
		Doors.Reset();
		for (TActorIterator<ABSDoorActor> It(World); It; ++It)
		{
			Doors.Add(*It);
		}
	}

	FVector Listener;
	if (Voices.Num() > 0 && GetListener(Listener))
	{
		int32 Traced = 0;
		for (int32 Step = 0; Step < Voices.Num() && Traced < GOcclusionPerUpdate; ++Step)
		{
			OcclusionCursor = (OcclusionCursor + 1) % Voices.Num();
			FBSVoice& Voice = Voices[OcclusionCursor];
			if (!Voice.bOcclusion || Voice.bStopping)
			{
				continue;
			}
			const FVector Source = Voice.Component->GetComponentLocation();
			if (FVector::DistSquared(Source, Listener) > FMath::Square(static_cast<double>(Voice.Falloff) * 1.15))
			{
				continue;
			}
			Voice.OpennessTarget = ComputeOpenness(Source);
			++Traced;
		}
	}

	UBSUISubsystem* UI = GetGameInstance()->GetSubsystem<UBSUISubsystem>();
	for (int32 Index = Captions.Num() - 1; Index >= 0; --Index)
	{
		if (Now >= Captions[Index].Time)
		{
			if (UI)
			{
				UI->ShowSubtitle(Captions[Index].Key, Captions[Index].Seconds);
			}
			Captions.RemoveAt(Index);
		}
	}
	UpdateScatter(DeltaTime);
}

bool UBSAudioSubsystem::GetListener(FVector& OutLocation) const
{
	const UWorld* World = GetGameInstance()->GetWorld();
	const APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
	if (!Controller)
	{
		return false;
	}
	FRotator Rotation;
	Controller->GetPlayerViewPoint(OutLocation, Rotation);
	return true;
}

float UBSAudioSubsystem::ComputeOpenness(const FVector& Source) const
{
	const UWorld* World = GetGameInstance()->GetWorld();
	FVector Listener;
	if (!World || !GetListener(Listener))
	{
		return 1.f;
	}
	const double Direct = FVector::Dist(Source, Listener);
	if (Direct < 60.0)
	{
		return 1.f;
	}

	FCollisionQueryParams Params(SCENE_QUERY_STAT(BSAudioOcclusion), false);
	Params.bReturnPhysicalMaterial = true;
	if (const APlayerController* Controller = World->GetFirstPlayerController())
	{
		Params.AddIgnoredActor(Controller->GetPawn());
	}
	// Door leaves are handled by their opening angle instead of by geometry.
	for (const TWeakObjectPtr<ABSDoorActor>& Door : Doors)
	{
		Params.AddIgnoredActor(Door.Get());
	}

	// Straight through the walls.
	float Through = 1.f;
	const FVector Direction = (Listener - Source) / Direct;
	// The source often sits on a surface: start a little toward the listener.
	FVector Start = Source + Direction * 12.0;
	for (int32 Pass = 0; Pass < 4 && Through > 0.05f; ++Pass)
	{
		FHitResult Hit;
		if (!World->LineTraceSingleByChannel(Hit, Start, Listener, ECC_Visibility, Params))
		{
			break;
		}
		const EBSSurface Surface = SurfaceFromPhysMat(Hit.PhysMaterial.Get());
		Through *= Surface == EBSSurface::Glass || Surface == EBSSurface::Fabric ? 0.75f : 0.4f;
		Start = Hit.ImpactPoint + Direction * 25.0;
		if (FVector::DotProduct(Listener - Start, Direction) <= 0.0)
		{
			break;
		}
	}
	Through *= ABSDoorActor::GetSoundTransmissionBetween(World, Source, Listener);
	if (Through > 0.75f)
	{
		return FMath::Clamp(Through, 0.f, 1.f);
	}

	// Around the corner through a door that stands open.
	float Around = 0.f;
	int32 Checked = 0;
	for (const TWeakObjectPtr<ABSDoorActor>& Weak : Doors)
	{
		const ABSDoorActor* Door = Weak.Get();
		if (!Door || Checked >= 3)
		{
			continue;
		}
		const float Transmission = Door->GetSoundTransmission();
		const FVector Opening = Door->GetActorTransform().TransformPosition(FVector(Door->LeafWidth * 0.5, 0.0, 120.0));
		const double Detour = FVector::Dist(Source, Opening) + FVector::Dist(Opening, Listener) - Direct;
		if (Transmission < 0.35f || Detour > 1100.0)
		{
			continue;
		}
		const float Gain = Transmission * 0.9f * FMath::Exp(static_cast<float>(-Detour / 800.0));
		if (Gain <= FMath::Max(Around, Through))
		{
			continue;
		}
		++Checked;
		if (!World->LineTraceTestByChannel(Source, Opening, ECC_Visibility, Params)
			&& !World->LineTraceTestByChannel(Opening, Listener, ECC_Visibility, Params))
		{
			Around = Gain;
		}
	}
	return FMath::Clamp(FMath::Max(Through, Around), 0.f, 1.f);
}

// ------------------------------------------------------------------------------------------- area

void UBSAudioSubsystem::SetAmbience(FName AreaId)
{
	if (Area == AreaId)
	{
		return;
	}
	const FBSAreaSound* Next = FindArea(AreaId);
	if (!Next && !AreaId.IsNone())
	{
		WarnOnce(AreaId, TEXT("area without an ambience entry; the current bed stays"));
		return;
	}
	const FBSAreaSound* Previous = FindArea(Area);
	Area = AreaId;
	// Stepping through a door is quick, wandering along a path is slow.
	const float Fade = Previous && Next && Previous->bInterior != Next->bInterior ? 1.1f : 2.6f;

	TSet<FName> Running;
	for (FBSVoice& Voice : Voices)
	{
		if (!Voice.bBed || Voice.bStopping || !IsValid(Voice.Component))
		{
			continue;
		}
		float Wanted = 0.f;
		if (Next)
		{
			for (const FBSBedLayer& Layer : Next->Layers)
			{
				if (Layer.Cue && Voice.Cue == FName(Layer.Cue))
				{
					Wanted = Layer.Volume;
				}
			}
		}
		if (Wanted <= 0.f)
		{
			Voice.bStopping = true;
			Voice.Component->FadeOut(Fade, 0.f);
			continue;
		}
		// Shared layers continue without a restart.
		Running.Add(Voice.Cue);
		Voice.Component->AdjustVolume(Fade, Wanted);
	}
	if (Next)
	{
		for (const FBSBedLayer& Layer : Next->Layers)
		{
			if (!Layer.Cue || Running.Contains(Layer.Cue))
			{
				continue;
			}
			// The layer level lives in the component's own fader, so that AdjustVolume can move it later.
			FPlayOptions Options;
			Options.FadeIn = Fade;
			Options.FadeLevel = Layer.Volume;
			Options.StartAt = FMath::FRandRange(0.f, 6.f);
			Options.bBed = true;
			Play(Layer.Cue, Options);
		}
		ScatterLeft = FMath::Max(6.f, Next->ScatterInterval * 0.5f);
	}
	ApplyReverb(AreaId);
	const UWorld* World = GetGameInstance()->GetWorld();
	if (UBSNoiseSystem* Noise = World ? World->GetSubsystem<UBSNoiseSystem>() : nullptr)
	{
		Noise->SetMasking(Next ? Next->Masking : 0.f);
	}
}

void UBSAudioSubsystem::ApplyReverb(FName AreaId)
{
	UWorld* World = GetGameInstance()->GetWorld();
	const FBSAreaSound* Entry = FindArea(AreaId);
	if (!World)
	{
		return;
	}
	if (!Entry)
	{
		UGameplayStatics::DeactivateReverbEffect(World, GReverbTag);
		return;
	}
	TObjectPtr<UReverbEffect>& Effect = Reverbs.FindOrAdd(AreaId);
	if (!Effect)
	{
		Effect = NewObject<UReverbEffect>(this);
		const FBSReverbValues Values = ReverbOf(Entry->Room);
		Effect->Density = 1.f;
		Effect->Diffusion = 0.9f;
		Effect->AirAbsorptionGainHF = 0.99f;
		Effect->RoomRolloffFactor = 0.f;
		Effect->Gain = Values.Gain;
		Effect->GainHF = Values.GainHF;
		Effect->DecayTime = Values.Decay;
		Effect->DecayHFRatio = Values.DecayHF;
		Effect->ReflectionsGain = Values.Reflections;
		Effect->ReflectionsDelay = Values.ReflectionsDelay;
		Effect->LateGain = Values.Late;
		Effect->LateDelay = Values.LateDelay;
	}
	// Same tag: the engine cross-fades from the previous room.
	UGameplayStatics::ActivateReverbEffect(World, Effect, GReverbTag, 1.f, 0.6f, 1.2f);
}

void UBSAudioSubsystem::UpdateScatter(float DeltaTime)
{
	const FBSAreaSound* Entry = FindArea(Area);
	FVector Listener;
	if (!Entry || Entry->ScatterInterval <= 0.f || GetGameInstance()->GetWorld()->IsPaused() || !GetListener(Listener))
	{
		return;
	}
	ScatterLeft -= DeltaTime;
	if (ScatterLeft > 0.f)
	{
		return;
	}
	ScatterLeft = Entry->ScatterInterval * FMath::FRandRange(0.6f, 1.6f);
	const float Angle = FMath::FRandRange(0.f, UE_TWO_PI);
	const FVector Direction(FMath::Cos(Angle), FMath::Sin(Angle), FMath::FRandRange(0.f, 0.35f));
	const FName Cue(GScatterCues[FMath::RandRange(0, static_cast<int32>(UE_ARRAY_COUNT(GScatterCues)) - 1)]);
	PlayCueAt(Cue, Listener + Direction * FMath::FRandRange(700.f, 1500.f), FMath::FRandRange(0.5f, 0.9f));
}

// ------------------------------------------------------------------------------------------- captions

void UBSAudioSubsystem::ScheduleCaption(const FBSAudioCueRow& Row, const USoundBase* Sound, const FVector* Location)
{
	const UWorld* World = GetGameInstance()->GetWorld();
	if (Row.SubtitleKey.IsNone() || !World)
	{
		return;
	}
	FVector Listener;
	if (Location && GetListener(Listener) && FVector::Dist(*Location, Listener) > Row.FalloffDistance * 0.8f)
	{
		return;
	}
	const float Duration = Row.bLoop ? 3.f : FMath::Clamp(Sound->GetDuration(), 1.5f, 60.f);

	// "Key_1", "Key_2", ... split a long line; each part gets time by its length.
	TArray<FName> Parts;
	int32 Letters = 0;
	for (int32 Index = 1; Index <= 12; ++Index)
	{
		const FName Part(*FString::Printf(TEXT("%s_%d"), *Row.SubtitleKey.ToString(), Index));
		if (!BSLoc::Has(Part))
		{
			break;
		}
		Parts.Add(Part);
		Letters += BSLoc::Text(Part).ToString().Len();
	}
	if (Parts.IsEmpty())
	{
		if (!BSLoc::Has(Row.SubtitleKey))
		{
			WarnOnce(Row.SubtitleKey, TEXT("caption text missing"));
			return;
		}
		Parts.Add(Row.SubtitleKey);
	}
	double Time = World->GetTimeSeconds();
	for (const FName Part : Parts)
	{
		FCaption Caption;
		Caption.Key = Part;
		Caption.Time = Time;
		Caption.Seconds = Parts.Num() == 1 ? Duration
			: Duration * static_cast<float>(BSLoc::Text(Part).ToString().Len()) / static_cast<float>(FMath::Max(1, Letters));
		Time += Caption.Seconds;
		Captions.Add(Caption);
	}
}

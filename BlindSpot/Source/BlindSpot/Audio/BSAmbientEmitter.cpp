#include "Audio/BSAmbientEmitter.h"

#include "Audio/BSAudioSubsystem.h"
#include "Components/AudioComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Sound/SoundAttenuation.h"
#include "TimerManager.h"

ABSAmbientEmitter::ABSAmbientEmitter()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
}

void ABSAmbientEmitter::BeginPlay()
{
	Super::BeginPlay();
	bWanted = true;
	// Emitters with the same cue must not run in phase.
	GetWorldTimerManager().SetTimer(Timer, this, &ABSAmbientEmitter::StartSound, FMath::FRandRange(0.1f, 3.f), false);
}

void ABSAmbientEmitter::EndPlay(const EEndPlayReason::Type Reason)
{
	SetPlaying(false, 0.f);
	Super::EndPlay(Reason);
}

void ABSAmbientEmitter::SetPlaying(bool bPlay, float FadeSeconds)
{
	if (bWanted == bPlay)
	{
		return;
	}
	bWanted = bPlay;
	GetWorldTimerManager().ClearTimer(Timer);
	if (bPlay)
	{
		StartSound();
		return;
	}
	const UGameInstance* GameInstance = GetGameInstance();
	UBSAudioSubsystem* Audio = GameInstance ? GameInstance->GetSubsystem<UBSAudioSubsystem>() : nullptr;
	if (Audio && Sound.IsValid())
	{
		Audio->StopComponent(Sound.Get(), FadeSeconds);
	}
	Sound = nullptr;
}

void ABSAmbientEmitter::StartSound()
{
	const UGameInstance* GameInstance = GetGameInstance();
	UBSAudioSubsystem* Audio = GameInstance ? GameInstance->GetSubsystem<UBSAudioSubsystem>() : nullptr;
	if (!bWanted || !Audio)
	{
		return;
	}
	UAudioComponent* Component = Audio->PlayCueAttached(CueId, Root);
	Sound = Component;
	if (!Component)
	{
		return;
	}
	if (Radius > 0.f)
	{
		FSoundAttenuationSettings Settings = Component->AttenuationOverrides;
		Settings.FalloffDistance = Radius;
		Settings.LPFRadiusMin = Radius * 0.25f;
		Settings.LPFRadiusMax = Radius;
		Settings.ReverbDistanceMax = FMath::Max(200.f, Radius);
		Component->AdjustAttenuation(Settings);
	}
	// 0 for loops: nothing to repeat.
	const float Length = Audio->GetCueDuration(CueId);
	if (Length > 0.f)
	{
		GetWorldTimerManager().SetTimer(Timer, this, &ABSAmbientEmitter::StartSound, Length + RepeatSeconds * FMath::FRandRange(0.5f, 1.5f), false);
	}
}

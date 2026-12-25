#include "Player/BSVitalsAudioComponent.h"

#include "Audio/BSAudioSubsystem.h"
#include "Components/AudioComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "TimerManager.h"

namespace BSVitals
{
	constexpr float Interval = 0.1f;
	constexpr float Audible = 0.02f;
	const FName Cues[] = { TEXT("Breath_Calm"), TEXT("Breath_Run"), TEXT("Breath_Fear"), TEXT("Heartbeat") };
}

UBSVitalsAudioComponent::UBSVitalsAudioComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UBSVitalsAudioComponent::BeginPlay()
{
	Super::BeginPlay();
	Voices.SetNum(NumVoices);
	GetWorld()->GetTimerManager().SetTimer(UpdateTimer, this, &UBSVitalsAudioComponent::Update, BSVitals::Interval, true);
}

void UBSVitalsAudioComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	for (UAudioComponent* Voice : Voices)
	{
		if (IsValid(Voice)) { Voice->Stop(); }
	}
	Super::EndPlay(EndPlayReason);
}

void UBSVitalsAudioComponent::SetState(float InExertion, float InFear, float InInjury, bool bInHoldingBreath)
{
	Exertion = InExertion;
	FearLevel = InFear;
	Injury = InInjury;
	bHoldingBreath = bInHoldingBreath;
}

void UBSVitalsAudioComponent::Update()
{
	const float RunLevel = FMath::SmoothStep(0.12f, 0.75f, Exertion);
	const float Scared = FMath::SmoothStep(0.4f, 0.95f, FearLevel) * (1.f - 0.75f * RunLevel);
	const float Quiet = 0.22f * (1.f - RunLevel) * (1.f - Scared);
	const float Pulse = FMath::Max3(FMath::SmoothStep(0.45f, 1.f, FearLevel), Injury * 0.9f, FMath::SmoothStep(0.7f, 1.f, Exertion) * 0.45f);

	// Hiding: he tries to breathe silently, the heart becomes the loudest thing in the locker.
	const float Mouth = bSilenced ? 0.f : (bHoldingBreath ? 0.45f : 1.f);
	UpdateVoice(Calm, Quiet * Mouth, 1.f);
	UpdateVoice(Run, RunLevel * Mouth, 0.94f + 0.12f * RunLevel);
	UpdateVoice(Fear, Scared * Mouth, 0.97f + 0.1f * FearLevel);
	UpdateVoice(Heart, bSilenced ? 0.f : Pulse * (bHoldingBreath ? 1.f : 0.75f), 0.9f + 0.4f * Pulse);
}

void UBSVitalsAudioComponent::UpdateVoice(EVoice Voice, float Volume, float Pitch)
{
	Levels[Voice] = FMath::FInterpTo(Levels[Voice], Volume, BSVitals::Interval, 1.8f);
	UAudioComponent* Component = Voices[Voice];
	const bool bPlaying = IsValid(Component) && Component->IsPlaying();

	if (Levels[Voice] < BSVitals::Audible)
	{
		if (bPlaying) { Component->FadeOut(0.4f, 0.f); }
		Voices[Voice] = nullptr;
		return;
	}
	if (!bPlaying)
	{
		// Restarts one-shot cues as well as loops; the delay keeps a missing cue from being requested ten times a second.
		const double Now = GetWorld()->GetTimeSeconds();
		if (Now < NextAttempt[Voice]) { return; }
		NextAttempt[Voice] = Now + 0.5;
		const UGameInstance* GameInstance = GetWorld()->GetGameInstance();
		UBSAudioSubsystem* Audio = GameInstance ? GameInstance->GetSubsystem<UBSAudioSubsystem>() : nullptr;
		Component = Audio ? Audio->PlayCueAttached(BSVitals::Cues[Voice], GetOwner()->GetRootComponent()) : nullptr;
		Voices[Voice] = Component;
		if (!Component)
		{
			NextAttempt[Voice] = Now + 30.0;
			return;
		}
		BaseVolumes[Voice] = Component->VolumeMultiplier;
	}
	Component->SetVolumeMultiplier(FMath::Max(0.01f, BaseVolumes[Voice] * Levels[Voice]));
	Component->SetPitchMultiplier(Pitch);
}

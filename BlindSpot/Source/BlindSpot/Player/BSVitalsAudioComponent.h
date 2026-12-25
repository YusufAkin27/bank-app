#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "BSVitalsAudioComponent.generated.h"

class UAudioComponent;

/** Breathing and heartbeat, cross-faded from exertion, fear and injury. */
UCLASS(ClassGroup = (BlindSpot))
class BLINDSPOT_API UBSVitalsAudioComponent : public UActorComponent
{
	GENERATED_BODY()
public:
	UBSVitalsAudioComponent();

	/** All 0..1. Cheap; call every frame. */
	void SetState(float InExertion, float InFear, float InInjury, bool bInHoldingBreath);
	void SetSilenced(bool bInSilenced) { bSilenced = bInSilenced; }

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	enum EVoice { Calm, Run, Fear, Heart, NumVoices };

	void Update();
	void UpdateVoice(EVoice Voice, float Volume, float Pitch);

	UPROPERTY(Transient) TArray<TObjectPtr<UAudioComponent>> Voices;
	float BaseVolumes[NumVoices] = {};
	float Levels[NumVoices] = {};
	double NextAttempt[NumVoices] = {};

	FTimerHandle UpdateTimer;
	float Exertion = 0.f;
	float FearLevel = 0.f;
	float Injury = 0.f;
	bool bHoldingBreath = false;
	bool bSilenced = false;
};

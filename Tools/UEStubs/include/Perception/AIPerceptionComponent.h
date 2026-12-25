// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/ActorComponent.h"
#include "Perception/AIPerceptionTypes.h"
#include "Perception/AISense.h"
class UAISenseConfig;
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FActorPerceptionUpdatedDelegate, AActor*, Actor, FAIStimulus, Stimulus)
class UAIPerceptionComponent : public UActorComponent { UE_STUB_CLASS(UAIPerceptionComponent, UActorComponent) FActorPerceptionUpdatedDelegate OnTargetPerceptionUpdated; void ConfigureSense(UAISenseConfig&); void SetDominantSense(TSubclassOf<UAISense>); void GetCurrentlyPerceivedActors(TSubclassOf<UAISense>, TArray<AActor*>&) const; void RequestStimuliListenerUpdate(); void SetSenseEnabled(TSubclassOf<UAISense>, const bool); void ForgetAll(); };

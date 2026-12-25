// Base of all horror events. One object per row of DT_HorrorEvents; behaviour is set by the row's Params string.
#pragma once

#include "CoreMinimal.h"
#include "Core/BSTypes.h"
#include "Engine/TimerHandle.h"
#include "UObject/Object.h"
#include "BSHorrorEvent.generated.h"

class ABSCreatureCharacter;
class ABSPlayerCharacter;
class UBSAudioSubsystem;
class UBSHorrorDirector;
class UBSSceneIndex;

UCLASS(Abstract)
class BLINDSPOT_API UBSHorrorEvent : public UObject
{
	GENERATED_BODY()
public:
	void Setup(FName InEventId, const FBSHorrorEventRow& InRow);
	FName GetEventId() const { return EventId; }
	/** Family=... in Params, else the class: relatives avoid each other. */
	FName GetFamily() const;
	bool IsLoud() const { return ReadBool(TEXT("Loud"), false); }

	/** True only when every target, asset and condition is there right now. No side effects. */
	virtual bool CanRun() { return false; }
	/** Called by the director. */
	void Start();
	/** Ends the event and undoes everything temporary. Safe to call twice. */
	void Finish();
	bool IsRunning() const { return bRunning; }
	/** At map start (0) and after a load: puts lasting changes back. */
	virtual void Prepare(int32 /*TimesFired*/) {}
	virtual bool SurvivesChase() const { return false; }

	virtual UWorld* GetWorld() const override;

protected:
	/** The event itself. Must lead to Finish(), directly or through a timer. */
	virtual void Run() {}
	virtual void OnFinish() {}

	// --- parameters ------------------------------------------------------------------------------------------
	FString ReadString(const TCHAR* Key, const TCHAR* Default = TEXT("")) const;
	FName ReadName(const TCHAR* Key, FName Default = NAME_None) const;
	float ReadFloat(const TCHAR* Key, float Default) const;
	int32 ReadInt(const TCHAR* Key, int32 Default) const;
	bool ReadBool(const TCHAR* Key, bool bDefault) const;

	// --- tools -----------------------------------------------------------------------------------------------
	/** Runs once after Seconds unless the event ends first. */
	void After(float Seconds, TFunction<void()> Action);
	/** Runs every Interval until the event ends. */
	void Every(float Interval, TFunction<void()> Action);
	UBSHorrorDirector* GetDirector() const;
	UBSAudioSubsystem* GetAudio() const;
	UBSSceneIndex* GetIndex() const;
	ABSPlayerCharacter* GetPlayer() const;
	/** The creature when it is hidden and free for a pose; null otherwise. */
	ABSCreatureCharacter* GetFreeCreature() const;
	bool HasCue(FName Cue) const;
	/** Horizontal view direction of the player. */
	FVector GetViewDirection() const;
	/** Actors matching Tag within [Min, Max] cm of the player, nearest first. */
	TArray<AActor*> FindTargets(FName Tag, float MinDistance, float MaxDistance) const;

private:
	FName EventId;
	FBSHorrorEventRow Row;
	TMap<FString, FString> Values;
	TArray<FTimerHandle> Timers;
	bool bRunning = false;
};

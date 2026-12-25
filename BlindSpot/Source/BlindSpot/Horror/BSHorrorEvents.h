// Concrete horror events. Parameters are documented at each class; defaults in brackets.
#pragma once

#include "CoreMinimal.h"
#include "Horror/BSHorrorEvent.h"
#include "BSHorrorEvents.generated.h"

class ABSAmbientEmitter;
class ABSApparition;
class ABSDoorActor;
class ABSMirrorActor;
class UAudioComponent;
class UPointLightComponent;

/**
 * A sound with no visible source. Cue; Place = Behind|Ahead|Side|Above|Far|Target|2D [Behind]; Distance [450]; Height [0];
 * Target, MaxRange [2500]; Repeat [1]; Interval [1.2]; Volume [1]; Duration [0 = cue length, needed for loops];
 * Duck [0 = no silence before it, else seconds]; Approach [0]: each repetition is this much closer.
 */
UCLASS()
class BLINDSPOT_API UBSHorrorEvent_Sound : public UBSHorrorEvent
{
	GENERATED_BODY()
public:
	virtual bool CanRun() override;
protected:
	virtual void Run() override;
	virtual void OnFinish() override;
private:
	bool FindPlace(FVector& OutLocation) const;
	void PlayNext();
	TWeakObjectPtr<UAudioComponent> Sound;
	TWeakObjectPtr<AActor> Target;
	FVector Place = FVector::ZeroVector;
	int32 Left = 0;
};

/**
 * Steps of somebody who is not there. Mode = Follow|Approach [Follow]; Distance [380]; EndDistance [160]; Seconds [14];
 * Interval [0.62]; Barefoot [0]: wet slaps of the Witness. Follow: walks in the player's rhythm and takes a few steps more
 * after he stops.
 */
UCLASS()
class BLINDSPOT_API UBSHorrorEvent_Steps : public UBSHorrorEvent
{
	GENERATED_BODY()
public:
	virtual bool CanRun() override;
protected:
	virtual void Run() override;
private:
	void Step();
	float StartTime = 0.f;
	int32 ExtraSteps = 0;
	bool bWalked = false;
};

/** A door acts by itself. Action = Close|Slam|Open|Rattle|Knock; MinDistance [250]; MaxDistance [1800]; Unseen [1]. */
UCLASS()
class BLINDSPOT_API UBSHorrorEvent_Door : public UBSHorrorEvent
{
	GENERATED_BODY()
public:
	virtual bool CanRun() override;
protected:
	virtual void Run() override;
private:
	ABSDoorActor* FindDoor() const;
	TWeakObjectPtr<ABSDoorActor> Door;
};

/** A prop moves. Target; Motion = Nudge|Roll|Rock|Swing; Cue [none]: on top of the prop's own sound; MinDistance [200]; MaxDistance [1600]; Seconds [4]; Unseen [0]. */
UCLASS()
class BLINDSPOT_API UBSHorrorEvent_Prop : public UBSHorrorEvent
{
	GENERATED_BODY()
public:
	virtual bool CanRun() override;
protected:
	virtual void Run() override;
	virtual void OnFinish() override;
private:
	AActor* FindProp() const;
	TWeakObjectPtr<UAudioComponent> Sound;
};

/**
 * A device switches itself on. Target; Cue; Repeat [1]; Interval [6]; Seconds [12]; StopDistance [0]: falls silent when the
 * player is this near; Light [0] lumens; Color [0.55,0.7,1]; Flicker [0]; MinDistance [300]; MaxDistance [2200].
 */
UCLASS()
class BLINDSPOT_API UBSHorrorEvent_Device : public UBSHorrorEvent
{
	GENERATED_BODY()
public:
	virtual bool CanRun() override;
protected:
	virtual void Run() override;
	virtual void OnFinish() override;
private:
	void PlayAgain();
	TWeakObjectPtr<AActor> Device;
	TWeakObjectPtr<UAudioComponent> Sound;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Light;
	int32 Left = 0;
};

/** Lamps of the player's area. Mode = Sequential|Dip [Sequential]; Seconds [7]: darkness; PerMeter [0.12]. */
UCLASS()
class BLINDSPOT_API UBSHorrorEvent_Lights : public UBSHorrorEvent
{
	GENERATED_BODY()
public:
	virtual bool CanRun() override;
protected:
	virtual void Run() override;
	virtual void OnFinish() override;
private:
	FName Circuit;
};

/**
 * Somebody stands there. Figure = Witness|Elif [Witness]; Target marker; Pose = Idle|Observe|Search|InspectLocker [Observe];
 * MinDistance [900]; MaxDistance [4500]; Hold [1.6]: seconds in view before it goes; Seconds [25]: waits to be seen;
 * Near [450]: leaves when he comes this close; Lightning [0]: shown by a bolt; Cue: when first seen. It appears and vanishes only while the player does not see the place.
 */
UCLASS()
class BLINDSPOT_API UBSHorrorEvent_Figure : public UBSHorrorEvent
{
	GENERATED_BODY()
public:
	virtual bool CanRun() override;
protected:
	virtual void Run() override;
	virtual void OnFinish() override;
private:
	AActor* FindMarker() const;
	bool IsElif() const { return ReadName(TEXT("Figure"), TEXT("Witness")) == TEXT("Elif"); }
	bool IsFigureVisible() const;
	void Watch();
	void Vanish();
	UPROPERTY(Transient) TObjectPtr<ABSApparition> Elif;
	FTransform Floor;
	float Seen = 0.f;
	float Waited = 0.f;
	bool bVanishing = false;
	/** Circuit cut for the moment in which it vanishes. */
	FName DarkCircuit;
};

/** Mirror nearby. Mode = Delay|Figure [Delay]; Delay [0.4] seconds; Seconds [8]. Figure: only the reflection shows it. */
UCLASS()
class BLINDSPOT_API UBSHorrorEvent_Mirror : public UBSHorrorEvent
{
	GENERATED_BODY()
public:
	virtual bool CanRun() override;
protected:
	virtual void Run() override;
	virtual void OnFinish() override;
private:
	ABSMirrorActor* FindMirror() const;
	TWeakObjectPtr<ABSMirrorActor> Mirror;
	float OldDelay = 0.f;
	bool bChangedDelay = false;
	bool bShowsFigure = false;
};

/** The security camera shows the player with the Witness behind him; the room itself stays empty. Seconds [5]; Target [Monitor_Main]. */
UCLASS()
class BLINDSPOT_API UBSHorrorEvent_Camera : public UBSHorrorEvent
{
	GENERATED_BODY()
public:
	virtual bool CanRun() override;
protected:
	virtual void Run() override;
	virtual void OnFinish() override;
};

/** Something is different on the second look. Old, New: tag prefixes of pairs with equal endings; Cue; MaxDistance [3000]. Lasting. */
UCLASS()
class BLINDSPOT_API UBSHorrorEvent_Swap : public UBSHorrorEvent
{
	GENERATED_BODY()
public:
	virtual bool CanRun() override;
	virtual void Prepare(int32 TimesFired) override;
protected:
	virtual void Run() override;
private:
	struct FPair
	{
		TWeakObjectPtr<AActor> Old;
		TWeakObjectPtr<AActor> New;
	};
	void CollectPairs();
	static void SetSwapped(const FPair& Pair, bool bSwapped);
	int32 FindUnseenPair() const;
	TArray<FPair> Pairs;
};

/** The flashlight fails. Seconds [3.5]. */
UCLASS()
class BLINDSPOT_API UBSHorrorEvent_Flashlight : public UBSHorrorEvent
{
	GENERATED_BODY()
public:
	virtual bool CanRun() override;
protected:
	virtual void Run() override;
};

/** Loudspeaker. Target [Speaker]; Cue; Static [1]. */
UCLASS()
class BLINDSPOT_API UBSHorrorEvent_Announcement : public UBSHorrorEvent
{
	GENERATED_BODY()
public:
	virtual bool CanRun() override;
protected:
	virtual void Run() override;
	virtual void OnFinish() override;
private:
	TWeakObjectPtr<UAudioComponent> Hiss;
};

/**
 * A shadow without a body. Mode = Follow|Cast [Follow]. Follow: a second, taller shadow walks behind the player's own, late by
 * Delay [0.7] s. Cast: the Witness stands at Target so that only its arm falls on a lit surface. Seconds [8].
 */
UCLASS()
class BLINDSPOT_API UBSHorrorEvent_Shadow : public UBSHorrorEvent
{
	GENERATED_BODY()
public:
	virtual bool CanRun() override;
protected:
	virtual void Run() override;
	virtual void OnFinish() override;
private:
	AActor* FindMarker() const;
	void Follow();
	struct FSample
	{
		double Time = 0.0;
		FTransform Floor;
	};
	TArray<FSample> Trail;
	bool bPosed = false;
};

/** The place is not the same. On, Off: variants; swapped only while the player neither sees nor stands in either. */
UCLASS()
class BLINDSPOT_API UBSHorrorEvent_Variant : public UBSHorrorEvent
{
	GENERATED_BODY()
public:
	virtual bool CanRun() override;
protected:
	virtual void Run() override;
};

/** Clocks tick louder, then all stop and the room goes silent. Target [HT_Clock]; Seconds [9]; MaxDistance [1800]. */
UCLASS()
class BLINDSPOT_API UBSHorrorEvent_Clock : public UBSHorrorEvent
{
	GENERATED_BODY()
public:
	virtual bool CanRun() override;
protected:
	virtual void Run() override;
	virtual void OnFinish() override;
private:
	TArray<TWeakObjectPtr<ABSAmbientEmitter>> Stopped;
	TWeakObjectPtr<UAudioComponent> Tick;
};

/** The real creature walks in, out of sight. State = Patrol|Stalk|Observe [Patrol]; Aggression [0.2]; Seconds [40]. */
UCLASS()
class BLINDSPOT_API UBSHorrorEvent_Creature : public UBSHorrorEvent
{
	GENERATED_BODY()
public:
	virtual bool CanRun() override;
	virtual bool SurvivesChase() const override { return true; }
protected:
	virtual void Run() override;
	virtual void OnFinish() override;
};

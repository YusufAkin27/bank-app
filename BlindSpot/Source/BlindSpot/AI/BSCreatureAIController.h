// Senses and actions of the Witness. The decision itself is BSLogic::CreatureBrain (no Behavior Tree asset needed).
#pragma once

#include "CoreMinimal.h"
#include "AIController.h"
#include "Core/BSTypes.h"
#include "Core/Logic/CreatureBrain.h"
#include "BSCreatureAIController.generated.h"

class ABSCreatureCharacter;
class ABSDoorActor;
class ABSHidingSpot;
class ABSPlayerCharacter;
class UAIPerceptionComponent;
class UAISenseConfig_Sight;
struct FAIStimulus;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FBSCreatureStateChanged, EBSCreatureState, OldState, EBSCreatureState, NewState);

UCLASS()
class BLINDSPOT_API ABSCreatureAIController : public AAIController
{
	GENERATED_BODY()
public:
	ABSCreatureAIController();

	UPROPERTY(BlueprintAssignable, Category = "BlindSpot|Creature") FBSCreatureStateChanged OnStateChanged;

	UFUNCTION(BlueprintPure, Category = "BlindSpot|Creature") EBSCreatureState GetState() const;
	/** Script override; the brain continues from there. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Creature") void SetState(EBSCreatureState NewState);
	/** Tells the creature once where the target is and starts a chase. The body must already be present. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Creature") void ForceChase(AActor* Target);
	/** Ends everything and hides the body. In plain view the body first walks to an unseen place. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Creature") void ForceDisappear();
	/** Called by the hiding spot. Whether the creature noticed is decided here. */
	void NotifyPlayerHid(ABSHidingSpot* Spot);

	/** Places the hidden body at an unseen floor transform and starts in the given state. False = place was visible. */
	bool EmergeAt(const FTransform& Floor, EBSCreatureState InitialState);
	/** Finds an unseen, reachable place 12-30 m from the player and emerges there. */
	bool EmergeSomewhereUnseen(EBSCreatureState InitialState);

	/** 0 = apparition that only watches, 1 = hunter. */
	void SetAggression(float InAggression) { Aggression = FMath::Clamp(InAggression, 0.f, 1.f); }
	float GetAggression() const { return Aggression; }
	/** Scripted first chase: an unseen hide is never inspected. */
	void SetMercy(bool bInMercy) { bMercy = bInMercy; }
	/** Freezes decisions while a script or a menu owns the scene. Holds are counted by reason. */
	void SetHold(bool bHold, FName Reason);
	/** Points visited first in the next search (room 207). */
	void SetScriptedSearch(const TArray<FVector>& Points) { ScriptedSearch = Points; ScriptedSearchIndex = 0; }

	bool IsHunting() const;
	/** The player was seen entering the current hiding spot. */
	bool SawPlayerHide() const { return Brain.SawHide(); }

	/** Reachable floor point that the player cannot see. */
	bool FindUnseenPoint(const FVector& Around, float MinRadius, float MaxRadius, FVector& OutFloor) const;

protected:
	virtual void OnPossess(APawn* InPawn) override;
	virtual void OnUnPossess() override;
	virtual void OnMoveCompleted(FAIRequestID RequestID, const FPathFollowingResult& Result) override;

private:
	UFUNCTION() void HandlePerception(AActor* Actor, FAIStimulus Stimulus);
	UFUNCTION() void HandleNoise(const FBSNoiseEvent& Noise);

	void Think();
	void ScheduleThink(float Delay);
	float ThinkInterval() const;
	BSLogic::BrainSenses GatherSenses(float Dt);
	void ApplyState(BSLogic::ECreature OldState, BSLogic::ECreature NewState);
	void EnterState(BSLogic::ECreature NewState);
	void RunState(BSLogic::ECreature State, float Dt);

	void RunPatrol(float Dt);
	void RunSearch(float Dt);
	void RunChase();
	void RunAttack();
	void RunInspect(float Dt);
	void RunStalk(float Dt);
	/** Walks to a place that the player does not see, if there is one. */
	void GoToCover();
	/** Walks to an exit or out of sight. */
	void LeaveScene();

	bool GoTo(const FVector& Floor, float AcceptRadius);
	void Halt();
	void FaceLocation(const FVector& Location);
	void UpdateDoors(float Dt);
	void UpdateStuck(float Dt);
	bool HasClearView(const ABSPlayerCharacter& Player) const;
	float ComputeSightQuality(const ABSPlayerCharacter& Player, float Distance) const;
	bool IsInReach(const ABSPlayerCharacter& Player) const;
	bool NextSearchPoint(FVector& OutPoint);
	void RollHidingSpots();
	ABSPlayerCharacter* GetPlayer() const;
	ABSCreatureCharacter* GetCreature() const;
	float Now() const;

	UPROPERTY(VisibleAnywhere, Category = "BlindSpot") TObjectPtr<UAIPerceptionComponent> Senses;
	UPROPERTY() TObjectPtr<UAISenseConfig_Sight> SightConfig;

	BSLogic::CreatureBrain Brain;
	EBSCreatureState Published = EBSCreatureState::Disappear;
	TSet<FName> Holds;
	float Aggression = 0.5f;
	bool bMercy = false;

	// --- memory: only what was seen or heard -----------------------------------------------------------------
	bool bSightStimulus = false;
	FVector LastKnown = FVector::ZeroVector;
	FVector LastSeenVelocity = FVector::ZeroVector;
	float LastSeenTime = -1000.f;
	FVector LastNoise = FVector::ZeroVector;
	float LastNoiseTime = -1000.f;
	bool bNewNoise = false;
	float NewNoiseSuspicion = 0.f;
	TWeakObjectPtr<ABSHidingSpot> SeenHideSpot;
	float SeenHideTime = -1000.f;

	// --- execution -------------------------------------------------------------------------------------------
	FTimerHandle ThinkTimer;
	float LastThink = 0.f;
	FVector Goal = FVector::ZeroVector;
	bool bHasGoal = false;
	bool bArrived = false;
	bool bPathFailed = false;
	bool bListenAtDoor = false;
	/** One reach for the player per visit, one listening pose per lead or noise. */
	bool bReached = false;
	bool bListened = false;
	float ListenedToNoise = -1000.f;
	bool bSideStep = false;
	float PauseLeft = 0.f;
	int32 PatrolIndex = INDEX_NONE;
	int32 PatrolDirection = 1;
	int32 SearchVisited = 0;
	int32 Inspections = 0;
	TArray<TWeakObjectPtr<ABSHidingSpot>> RolledSpots;
	TWeakObjectPtr<ABSHidingSpot> ChosenSpot;
	/** Torn open in the last inspection. */
	TWeakObjectPtr<ABSHidingSpot> OpenedSpot;
	bool bInspectionFinished = false;
	float InspectSeconds = 0.f;
	bool bStrikeResolved = false;
	TArray<FVector> ScriptedSearch;
	int32 ScriptedSearchIndex = 0;

	// --- doors and getting stuck -----------------------------------------------------------------------------
	TWeakObjectPtr<ABSDoorActor> WaitingDoor;
	float DoorWait = 0.f;
	/** Seconds until the hand of the door clip presses the handle; 0 without the clip. */
	float DoorHandleTime = 0.f;
	bool bDoorAsked = false;
	TMap<TWeakObjectPtr<ABSDoorActor>, float> BlockedDoors;
	FVector StuckAnchor = FVector::ZeroVector;
	float StuckSeconds = 0.f;
};

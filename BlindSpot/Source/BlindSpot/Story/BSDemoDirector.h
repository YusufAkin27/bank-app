// Runs the eight scenes of the demo. The step always follows from the story flags (BSDemoFlow.h), never from a stored
// position in a script: loading any checkpoint, or doing things early, cannot stall the story.
#pragma once

#include <initializer_list>

#include "CoreMinimal.h"
#include "Engine/TimerHandle.h"
#include "GameFramework/Actor.h"
#include "Story/BSDemoFlow.h"
#include "BSDemoDirector.generated.h"

class ABSCreatureAIController;
class ABSCreatureCharacter;
class ABSDoorActor;
class ABSPlayerCharacter;
class UBSAudioSubsystem;
class UBSHorrorDirector;
class UBSObjectiveSubsystem;
class UBSPowerSubsystem;
class UBSSceneIndex;
class UBSUISubsystem;

UCLASS()
class BLINDSPOT_API ABSDemoDirector : public AActor
{
	GENERATED_BODY()
public:
	ABSDemoDirector();

	/** "Forest" (scenes 1-4) or "Hospital" (scenes 5-8). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName Section = TEXT("Forest");

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	using EStep = BSLogic::EDemoStep;

	void Begin();
	void Update();
	BSLogic::DemoFlags GatherFlags();
	void EnterStep(EStep NewStep);
	void UpdateStep();
	void UpdateHints();
	/** Puts the map into the state the flags describe. Saves normally do this already; a chapter start or a cheat does not. */
	void EnforceWorld();

	// Scenes 1-4
	void UpdateDrive();
	void UpdateLeaveCar();
	void UpdateFlashlight();
	void UpdateForestPath();
	void UpdateWindowFigure();
	void SetWindowLamp(bool bOn);
	void UpdateWayIn();
	void EnterHospital();

	// Scenes 5-8
	void UpdateEntrance();
	void UpdateLobby();
	void UpdateCameras();
	void StartPowerCut();
	void UpdateFuse();
	void UpdateChase();
	void StartChase();
	void FinishChase();
	void SwapCorridor();
	void UpdateLeaveRoom();
	/** Fallback of the swap: a moment of darkness, and he stands in room 207 again. */
	void LoseTime();
	void UpdatePhoto();
	void StartFinale();

	// Tools
	bool Has(FName Flag) const;
	void Mark(FName Flag);
	/** Runs once, also when the step has changed meanwhile. */
	void After(float Seconds, TFunction<void()> Action);
	void Say(FName Key, float Seconds = 4.f);
	void Objective(FName Id);
	void Suspend(bool bSuspended);
	void Save(FName Checkpoint);
	void LockInput(bool bLocked);
	bool Give(FName ItemId);
	FName AreaOfPlayer() const;
	float DistanceTo(FName Tag) const;
	bool IsMenuOpen() const;
	ABSDoorActor* FindDoor(FName Tag) const;
	/** Stands the creature at one of the markers while nobody looks; it waits there without thinking. */
	bool PlaceCreature(std::initializer_list<const TCHAR*> Markers);
	void ReleaseCreature();

	ABSPlayerCharacter* Player() const;
	ABSCreatureCharacter* Creature() const;
	ABSCreatureAIController* Brain() const;
	UBSSceneIndex* Index() const;
	UBSAudioSubsystem* Audio() const;
	UBSUISubsystem* UI() const;
	UBSObjectiveSubsystem* Story() const;
	UBSHorrorDirector* Horror() const;
	UBSPowerSubsystem* Power() const;

	bool bHospital = false;
	EStep Step = EStep::Done;
	/** Seconds in the current step; stands still while the game is paused. */
	float StepTime = 0.f;
	/** Position inside a step; 0 on entry. */
	int32 Phase = 0;
	float PhaseTime = 0.f;

	// Scene 3
	bool bForestFigurePlaced = false;
	bool bForestFigureLeaving = false;
	float PathStepsTime = 0.f;
	float ForestFigureTime = 0.f;
	// Scene 4
	int32 WindowPhase = 0;
	float WindowTime = 0.f;
	float WindowSeen = 0.f;
	float AtSideDoor = 0.f;
	// Scenes 6 and 7
	float CameraSeconds = 0.f;
	float CalmSeconds = 0.f;
	float SeenSeconds = 0.f;
	float LastDismiss = -100.f;
	// Hints
	FName HintedObjective;
	float ObjectiveTime = 0.f;
	float NextHint = 0.f;

	bool bPowerCutRunning = false;
	bool bTravelStarted = false;
	bool bFinaleRunning = false;
	bool bRoomDoorShut = false;

	FTimerHandle UpdateTimer;
};

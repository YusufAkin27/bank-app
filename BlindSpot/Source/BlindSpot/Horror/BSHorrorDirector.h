// Watches the player, keeps the tension curve and decides what happens when.
#pragma once

#include "CoreMinimal.h"
#include "Core/BSTypes.h"
#include "Core/Logic/EventScheduler.h"
#include "Core/Logic/TensionModel.h"
#include "Subsystems/WorldSubsystem.h"
#include "BSHorrorDirector.generated.h"

class ABSPlayerCharacter;
class UBSHorrorEvent;
class UDataTable;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FBSHorrorEventFired, FName, EventId);

UCLASS()
class BLINDSPOT_API UBSHorrorDirector : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	UPROPERTY(BlueprintAssignable, Category = "BlindSpot|Horror") FBSHorrorEventFired OnEventFired;

	UFUNCTION(BlueprintPure, Category = "BlindSpot|Horror") float GetTension() const { return Tension.GetTension(); }
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Horror") EBSTensionBand GetBand() const;
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Horror") bool IsRelief() const { return Tension.IsRelief(); }
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Horror") void AddTension(float Delta, FName Reason);

	/** No random events while any reason is set. Tension keeps running. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Horror") void SetSuspended(bool bSuspended, FName Reason);
	/** bForce ignores tension, cooldown and limits, but never the event's own CanRun. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Horror") bool TryTriggerEvent(FName EventId, bool bForce);
	/** Something scripted happened: keep random events away for a while. */
	void NotifyScripted(bool bLoud);
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Horror") void NotifyCreatureEncounter();
	void NotifyCreatureState(EBSCreatureState OldState, EBSCreatureState NewState);

	void CaptureHistory(TMap<FName, int32>& Out) const;
	void RestoreHistory(const TMap<FName, int32>& In);

	bool IsBeingChased() const { return bChased; }
	/** Suspended, menu open, dead, chased, or an event is still running. */
	bool IsBlocked() const;
	bool IsInSafeZone() const { return bSafeZone; }
	void SetSafeZone(bool bInside) { bSafeZone = bInside; }
	FName GetArea() const { return Area; }
	/** Sound of a place that is no volume (the car). None = back to the player's area. */
	void SetAmbienceOverride(FName AmbienceId);
	/** Circuit that lights the player's area. */
	FName GetAreaCircuit() const;
	bool ReduceFlashes() const;

	/** Called by an event when it has ended. */
	void HandleEventFinished(UBSHorrorEvent* Event);

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	void Step(float Dt);
	void LoadEvents();
	void UpdateArea(float Dt);
	BSLogic::TensionInputs GatherInputs(const ABSPlayerCharacter& Player);
	void UpdateMusic(float Dt);
	bool IsRowAllowed(const FBSHorrorEventRow& Row) const;
	bool Fire(FName EventId);
	double Now() const;

	/** One instance per table row; created once. */
	UPROPERTY(Transient) TMap<FName, TObjectPtr<UBSHorrorEvent>> Events;
	UPROPERTY(Transient) TMap<FName, FBSHorrorEventRow> Rows;
	UPROPERTY(Transient) TObjectPtr<UBSHorrorEvent> ActiveEvent;

	BSLogic::TensionModel Tension;
	BSLogic::EventScheduler Scheduler;
	TSet<FName> Suspensions;
	FName Area;
	FName AmbienceOverride;
	double AreaSince = 0.0;
	double LastEncounter = -1000.0;
	double ChaseEnded = -1000.0;
	double ActiveSince = 0.0;
	float Accumulated = 0.f;
	float HidingSeconds = 0.f;
	bool bChased = false;
	bool bSafeZone = false;
	bool bBegun = false;
};

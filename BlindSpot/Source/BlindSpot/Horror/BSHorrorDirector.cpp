#include "Horror/BSHorrorDirector.h"

#include "AI/BSCreatureCharacter.h"
#include "Audio/BSAudioSubsystem.h"
#include "Core/BSProjectSettings.h"
#include "Engine/DataTable.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Environment/BSVariantSubsystem.h"
#include "Horror/BSHorrorEvent.h"
#include "Horror/BSRealityComponent.h"
#include "Horror/BSSceneIndex.h"
#include "Player/BSFlashlightComponent.h"
#include "Player/BSPlayerCharacter.h"
#include "Story/BSObjectiveSubsystem.h"
#include "UI/BSSettingsSubsystem.h"
#include "UI/BSUISubsystem.h"

DEFINE_LOG_CATEGORY_STATIC(LogBSHorror, Log, All);

namespace
{
	constexpr float GStepSeconds = 0.25f;
	/** An event that forgets to finish must not silence the rest of the game. */
	constexpr double GMaxEventSeconds = 60.0;
	const TCHAR* const GTensionKey = TEXT("State.Tension");

	struct FBSAreaInfo
	{
		const TCHAR* Area;
		float Threat;
		const TCHAR* Circuit;
	};

	const FBSAreaInfo GAreaInfo[] =
	{
		{ TEXT("Road"), 0.25f, TEXT("Exterior") },
		{ TEXT("ForestPath"), 0.55f, TEXT("Exterior") },
		{ TEXT("Yard"), 0.45f, TEXT("Exterior") },
		{ TEXT("GuardBooth"), 0.2f, TEXT("Exterior") },
		{ TEXT("Lobby"), 0.45f, TEXT("Lobby") },
		{ TEXT("SecurityRoom"), 0.4f, TEXT("Security") },
		{ TEXT("WardCorridor"), 0.85f, TEXT("Ward") },
		{ TEXT("PatientRoom"), 0.6f, TEXT("Ward") },
		{ TEXT("ElectricalRoom"), 0.7f, TEXT("Ward") }
	};

	const FBSAreaInfo* FindAreaInfo(FName Area)
	{
		for (const FBSAreaInfo& Info : GAreaInfo)
		{
			if (Area == FName(Info.Area))
			{
				return &Info;
			}
		}
		return nullptr;
	}

	std::string ToStd(FName Name) { return std::string(TCHAR_TO_UTF8(*Name.ToString())); }

	template <typename TSubsystem>
	TSubsystem* GameSubsystem(const UWorld* World)
	{
		const UGameInstance* GameInstance = World ? World->GetGameInstance() : nullptr;
		return GameInstance ? GameInstance->GetSubsystem<TSubsystem>() : nullptr;
	}

	bool IsHunt(EBSCreatureState State)
	{
		return State == EBSCreatureState::Chase || State == EBSCreatureState::Attack || State == EBSCreatureState::InspectHidingSpot;
	}
}

// ------------------------------------------------------------------------------------------- lifecycle

bool UBSHorrorDirector::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UBSHorrorDirector::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UBSHorrorDirector, STATGROUP_Tickables);
}

double UBSHorrorDirector::Now() const
{
	return GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
}

void UBSHorrorDirector::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	LoadEvents();
	Scheduler.MarkExternal(Now(), false);
	AreaSince = Now();
	bBegun = true;
}

void UBSHorrorDirector::Deinitialize()
{
	// The world goes with everything the event had placed: nothing to undo.
	ActiveEvent = nullptr;
	Events.Reset();
	bBegun = false;
	Super::Deinitialize();
}

void UBSHorrorDirector::LoadEvents()
{
	const UDataTable* Table = UBSProjectSettings::Get()->HorrorEventTable.LoadSynchronous();
	if (!Table || Table->GetRowStruct() != FBSHorrorEventRow::StaticStruct())
	{
		UE_LOG(LogBSHorror, Warning, TEXT("DT_HorrorEvents is missing or has another row type: no random events."));
		return;
	}
	std::vector<BSLogic::EventDef> Defs;
	Table->ForeachRow<FBSHorrorEventRow>(TEXT("BSHorror"), [this, &Defs](const FName& Id, const FBSHorrorEventRow& Row)
	{
		const FString ClassPath = TEXT("/Script/BlindSpot.") + Row.EventClass.ToString();
		UClass* Class = FindObject<UClass>(nullptr, *ClassPath);
		if (!Class || !Class->IsChildOf(UBSHorrorEvent::StaticClass()) || Class->HasAnyClassFlags(CLASS_Abstract))
		{
			UE_LOG(LogBSHorror, Error, TEXT("Event '%s': unknown class '%s'."), *Id.ToString(), *ClassPath);
			return;
		}
		UBSHorrorEvent* Event = NewObject<UBSHorrorEvent>(this, Class);
		Event->Setup(Id, Row);
		Events.Add(Id, Event);
		Rows.Add(Id, Row);

		BSLogic::EventDef Def;
		Def.Id = ToStd(Id);
		Def.Family = ToStd(Event->GetFamily());
		Def.MinTension = Row.MinTension;
		Def.MaxTension = Row.MaxTension;
		Def.Weight = Row.Weight;
		Def.Cooldown = Row.Cooldown;
		Def.MaxOccurrences = Row.MaxOccurrences;
		Def.MaxReality = Row.MaxReality;
		Def.bLoud = Event->IsLoud();
		Defs.push_back(MoveTemp(Def));
	});
	Scheduler.SetEvents(MoveTemp(Defs));
	for (const TPair<FName, TObjectPtr<UBSHorrorEvent>>& Pair : Events)
	{
		Pair.Value->Prepare(0);
	}
}

// ------------------------------------------------------------------------------------------- update

void UBSHorrorDirector::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!bBegun)
	{
		return;
	}
	Accumulated += DeltaTime;
	if (Accumulated >= GStepSeconds)
	{
		const float Dt = FMath::Min(Accumulated, 1.f);
		Accumulated = 0.f;
		Step(Dt);
	}
}

void UBSHorrorDirector::Step(float Dt)
{
	const ABSPlayerCharacter* Player = UBSSceneIndex::GetPlayer(GetWorld());
	if (!Player)
	{
		return;
	}
	UpdateArea(Dt);
	HidingSeconds = Player->IsHidden_BS() ? HidingSeconds + Dt : 0.f;
	Tension.Update(Dt, GatherInputs(*Player));
	UpdateMusic(Dt);

	if (ActiveEvent && Now() - ActiveSince > GMaxEventSeconds)
	{
		UE_LOG(LogBSHorror, Warning, TEXT("Event '%s' was cut off."), *ActiveEvent->GetEventId().ToString());
		ActiveEvent->Finish();
	}
	if (ActiveEvent && bChased && !ActiveEvent->SurvivesChase())
	{
		ActiveEvent->Finish();
	}
	if (IsBlocked())
	{
		return;
	}

	BSLogic::EventContext Context;
	Context.Now = Now();
	Context.Tension = Tension.GetTension();
	Context.Reality = Player->GetReality() ? Player->GetReality()->GetStability() : 100.f;
	Context.bRelief = Tension.IsRelief();
	const BSLogic::EventDef* Pick = Scheduler.Pick(Context,
		[this](const BSLogic::EventDef& Def)
		{
			const FName Id(UTF8_TO_TCHAR(Def.Id.c_str()));
			const FBSHorrorEventRow* Row = Rows.Find(Id);
			UBSHorrorEvent* Event = Events.FindRef(Id);
			return Row && Event && IsRowAllowed(*Row) && Event->CanRun();
		},
		[]() { return FMath::FRand(); });
	if (Pick)
	{
		Fire(FName(UTF8_TO_TCHAR(Pick->Id.c_str())));
	}
}

void UBSHorrorDirector::UpdateArea(float Dt)
{
	const UBSVariantSubsystem* Variants = GetWorld()->GetSubsystem<UBSVariantSubsystem>();
	const FName Current = Variants ? Variants->GetPlayerArea() : NAME_None;
	// Gaps between two volumes keep the last area.
	if (Current.IsNone() || Current == Area)
	{
		return;
	}
	Area = Current;
	AreaSince = Now();
	UBSAudioSubsystem* Audio = GameSubsystem<UBSAudioSubsystem>(GetWorld());
	if (Audio)
	{
		// The variant subsystem sets the bed of every new area itself; an override (sitting in the car) wins over it.
		Audio->SetAmbience(AmbienceOverride.IsNone() ? Area : AmbienceOverride);
	}
}

void UBSHorrorDirector::SetAmbienceOverride(FName AmbienceId)
{
	if (AmbienceOverride == AmbienceId)
	{
		return;
	}
	AmbienceOverride = AmbienceId;
	if (UBSAudioSubsystem* Audio = GameSubsystem<UBSAudioSubsystem>(GetWorld()))
	{
		Audio->SetAmbience(AmbienceId.IsNone() ? Area : AmbienceId);
	}
}

BSLogic::TensionInputs UBSHorrorDirector::GatherInputs(const ABSPlayerCharacter& Player)
{
	BSLogic::TensionInputs In;
	const FBSAreaInfo* Info = FindAreaInfo(Area);
	In.AreaThreat = Info ? Info->Threat : 0.4f;
	In.DarknessSeconds = Player.IsInDarkness() ? Player.GetDarknessSeconds() : 0.f;
	In.SecondsSinceEvent = static_cast<float>(Now() - Scheduler.GetLastEventTime());
	In.SecondsSinceEncounter = static_cast<float>(Now() - LastEncounter);
	In.RunFraction = Player.GetRunFraction();
	In.LookBackRate = Player.GetLookBackRate();
	In.HidingSeconds = HidingSeconds;
	In.bFlashlightOn = Player.GetFlashlight() && Player.GetFlashlight()->IsOn();
	In.FlashlightBattery01 = Player.GetFlashlight() ? Player.GetFlashlight()->GetBattery01() : 0.f;
	const UBSObjectiveSubsystem* Story = GameSubsystem<UBSObjectiveSubsystem>(GetWorld());
	In.StoryProgress = Story ? Story->GetStoryProgress() : 0.f;
	In.DwellSeconds = static_cast<float>(Now() - AreaSince);
	In.bSafeZone = bSafeZone;
	In.bBeingChased = bChased;
	UBSSceneIndex* Index = UBSSceneIndex::Get(GetWorld());
	const ABSCreatureCharacter* Creature = Index ? Index->GetCreature(false) : nullptr;
	In.bCreatureVisible = Creature && Creature->IsVisibleToPlayer();
	if (In.bCreatureVisible)
	{
		LastEncounter = Now();
	}
	return In;
}

void UBSHorrorDirector::UpdateMusic(float /*Dt*/)
{
	UBSAudioSubsystem* Audio = GameSubsystem<UBSAudioSubsystem>(GetWorld());
	if (!Audio)
	{
		return;
	}
	static const FName Dread(TEXT("Mus_Dread"));
	const bool bPlaying = Audio->IsLoopPlaying(Dread);
	const float Value = Tension.GetTension();
	// Rises late and leaves early, so that it does not announce every event.
	if (!bPlaying && !bChased && Value > 62.f && Suspensions.IsEmpty() && Now() - ChaseEnded > 12.0)
	{
		Audio->StartLoop(Dread, 9.f);
	}
	else if (bPlaying && (bChased || Value < 46.f))
	{
		Audio->StopLoop(Dread, bChased ? 0.6f : 8.f);
	}
}

// ------------------------------------------------------------------------------------------- queries

EBSTensionBand UBSHorrorDirector::GetBand() const
{
	return static_cast<EBSTensionBand>(static_cast<uint8>(Tension.GetBand()));
}

bool UBSHorrorDirector::IsBlocked() const
{
	const ABSPlayerCharacter* Player = UBSSceneIndex::GetPlayer(GetWorld());
	const UBSUISubsystem* UI = GameSubsystem<UBSUISubsystem>(GetWorld());
	return Suspensions.Num() > 0 || ActiveEvent != nullptr || bChased || !Player || Player->GetHealth() <= 0.f || (UI && UI->IsAnyMenuOpen());
}

FName UBSHorrorDirector::GetAreaCircuit() const
{
	const FBSAreaInfo* Info = FindAreaInfo(Area);
	return Info ? FName(Info->Circuit) : NAME_None;
}

bool UBSHorrorDirector::ReduceFlashes() const
{
	const UBSSettingsSubsystem* Settings = GameSubsystem<UBSSettingsSubsystem>(GetWorld());
	return Settings && Settings->Get().bReduceFlashes;
}

bool UBSHorrorDirector::IsRowAllowed(const FBSHorrorEventRow& Row) const
{
	if (Row.Areas.Num() > 0 && !Row.Areas.Contains(Area))
	{
		return false;
	}
	const UBSObjectiveSubsystem* Story = GameSubsystem<UBSObjectiveSubsystem>(GetWorld());
	if (!Row.RequiredFlag.IsNone() && !(Story && Story->HasFlag(Row.RequiredFlag)))
	{
		return false;
	}
	return Row.BlockingFlag.IsNone() || !(Story && Story->HasFlag(Row.BlockingFlag));
}

// ------------------------------------------------------------------------------------------- commands

void UBSHorrorDirector::AddTension(float Delta, FName Reason)
{
	Tension.AddImpulse(Delta);
	UE_LOG(LogBSHorror, Verbose, TEXT("Tension %+.1f (%s) = %.1f"), Delta, *Reason.ToString(), Tension.GetTension());
}

void UBSHorrorDirector::SetSuspended(bool bSuspended, FName Reason)
{
	if (bSuspended)
	{
		Suspensions.Add(Reason);
	}
	else
	{
		Suspensions.Remove(Reason);
	}
}

void UBSHorrorDirector::NotifyScripted(bool bLoud)
{
	Scheduler.MarkExternal(Now(), bLoud);
}

bool UBSHorrorDirector::TryTriggerEvent(FName EventId, bool bForce)
{
	UBSHorrorEvent* Event = Events.FindRef(EventId);
	const FBSHorrorEventRow* Row = Rows.Find(EventId);
	if (!Event || !Row || ActiveEvent)
	{
		return false;
	}
	if (!bForce)
	{
		const ABSPlayerCharacter* Player = UBSSceneIndex::GetPlayer(GetWorld());
		const BSLogic::EventDef* Def = Scheduler.Find(ToStd(EventId));
		BSLogic::EventContext Context;
		Context.Now = Now();
		Context.Tension = Tension.GetTension();
		Context.Reality = Player && Player->GetReality() ? Player->GetReality()->GetStability() : 100.f;
		Context.bRelief = Tension.IsRelief();
		if (IsBlocked() || !Def || !Scheduler.IsEligible(*Def, Context) || !IsRowAllowed(*Row))
		{
			return false;
		}
	}
	return Event->CanRun() && Fire(EventId);
}

bool UBSHorrorDirector::Fire(FName EventId)
{
	UBSHorrorEvent* Event = Events.FindRef(EventId);
	const FBSHorrorEventRow* Row = Rows.Find(EventId);
	if (!Event || !Row)
	{
		return false;
	}
	UE_LOG(LogBSHorror, Log, TEXT("Event %s at tension %.0f in %s"), *EventId.ToString(), Tension.GetTension(), *Area.ToString());
	ActiveEvent = Event;
	ActiveSince = Now();
	Scheduler.MarkFired(ToStd(EventId), Now());
	Event->Start();
	Tension.AddImpulse(Row->TensionDelta);
	const ABSPlayerCharacter* Player = UBSSceneIndex::GetPlayer(GetWorld());
	if (Row->RealityCost > 0.f && Player && Player->GetReality())
	{
		Player->GetReality()->ApplyLoss(Row->RealityCost, EventId);
	}
	OnEventFired.Broadcast(EventId);
	return true;
}

void UBSHorrorDirector::HandleEventFinished(UBSHorrorEvent* Event)
{
	if (ActiveEvent == Event)
	{
		ActiveEvent = nullptr;
		// The gap to the next event counts from the end of this one.
		Scheduler.MarkExternal(Now(), false);
	}
}

void UBSHorrorDirector::NotifyCreatureEncounter()
{
	LastEncounter = Now();
	Scheduler.MarkExternal(Now(), true);
	Tension.AddImpulse(18.f);
}

void UBSHorrorDirector::NotifyCreatureState(EBSCreatureState OldState, EBSCreatureState NewState)
{
	const bool bWas = bChased;
	bChased = IsHunt(NewState);
	if (bChased == bWas)
	{
		return;
	}
	UBSAudioSubsystem* Audio = GameSubsystem<UBSAudioSubsystem>(GetWorld());
	static const FName Chase(TEXT("Mus_Chase"));
	if (bChased)
	{
		NotifyCreatureEncounter();
		if (Audio)
		{
			Audio->StartLoop(Chase, 0.25f);
		}
	}
	else
	{
		ChaseEnded = Now();
		LastEncounter = Now();
		if (Audio)
		{
			Audio->StopLoop(Chase, 3.5f);
		}
	}
}

// ------------------------------------------------------------------------------------------- save

void UBSHorrorDirector::CaptureHistory(TMap<FName, int32>& Out) const
{
	Out.Reset();
	for (const std::pair<const std::string, int>& Pair : Scheduler.GetCounts())
	{
		Out.Add(FName(UTF8_TO_TCHAR(Pair.first.c_str())), Pair.second);
	}
	Out.Add(GTensionKey, FMath::RoundToInt(Tension.GetTension()));
}

void UBSHorrorDirector::RestoreHistory(const TMap<FName, int32>& In)
{
	std::unordered_map<std::string, int> Counts;
	for (const TPair<FName, int32>& Pair : In)
	{
		if (Pair.Key == GTensionKey)
		{
			// Never start a loaded game at a peak.
			Tension.Restore(FMath::Min(static_cast<float>(Pair.Value), 45.f), BSLogic::EPacing::BuildUp, 0.f);
			continue;
		}
		Counts[ToStd(Pair.Key)] = Pair.Value;
		if (UBSHorrorEvent* Event = Events.FindRef(Pair.Key))
		{
			// Lasting changes (swapped writings and photos) are put back.
			Event->Prepare(Pair.Value);
		}
	}
	Scheduler.Restore(Counts, Now());
}

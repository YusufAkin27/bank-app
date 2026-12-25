#include "Story/BSDemoDirector.h"

#include "AI/BSCreatureAIController.h"
#include "AI/BSCreatureCharacter.h"
#include "Audio/BSAudioSubsystem.h"
#include "BlindSpot.h"
#include "Components/AudioComponent.h"
#include "Components/LightComponent.h"
#include "Core/BSGameInstance.h"
#include "Core/BSTypes.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Environment/BSPowerSubsystem.h"
#include "Environment/BSSecurityMonitor.h"
#include "Environment/BSVariantSubsystem.h"
#include "Environment/BSVehicleActor.h"
#include "Environment/BSWeatherController.h"
#include "GameFramework/Controller.h"
#include "GameFramework/PlayerStart.h"
#include "Horror/BSHorrorDirector.h"
#include "Horror/BSRealityComponent.h"
#include "Horror/BSSceneIndex.h"
#include "Interaction/BSDoorActor.h"
#include "Interaction/BSWorldHelpers.h"
#include "Inventory/BSInventoryComponent.h"
#include "Player/BSFlashlightComponent.h"
#include "Player/BSPlayerCharacter.h"
#include "Save/BSSaveSubsystem.h"
#include "Story/BSObjectiveSubsystem.h"
#include "Story/BSStoryTypes.h"
#include "TimerManager.h"
#include "UI/BSUISubsystem.h"

namespace BSDemo
{
	constexpr float Interval = 0.2f;
	const FName Reason(TEXT("Demo"));
	const FName WardCircuit(TEXT("Ward"));
	const FName LobbyCircuit(TEXT("Lobby"));
	const FName SecurityCircuit(TEXT("Security"));
	const FName Circuits[] = { WardCircuit, LobbyCircuit, SecurityCircuit };
	const FName Before(TEXT("Ward_Before"));
	const FName Changed(TEXT("Ward_After"));
	/** The thought about the register comes only once, also across saves. */
	const FName RegisterThought(TEXT("Demo.RegisterThought"));

	void Lightning(const UWorld* World, float Meters)
	{
		for (TActorIterator<ABSWeatherController> It(World); It; ++It)
		{
			It->TriggerLightning(Meters);
			return;
		}
	}
}

ABSDemoDirector::ABSDemoDirector()
{
	PrimaryActorTick.bCanEverTick = false;
}

// ------------------------------------------------------------------------------------------- lifecycle

void ABSDemoDirector::BeginPlay()
{
	Super::BeginPlay();
	bHospital = Section == TEXT("Hospital");
	const UBSSaveSubsystem* Saves = BSWorld::GameSubsystem<UBSSaveSubsystem>(this);
	const bool bLoading = Saves && Saves->HasPendingLoad();
	if (!bHospital && !bLoading && !Has(BSFlags::CarStopped) && !Has(BSFlags::LeftCar) && UI())
	{
		// Scene 1 starts black. The game mode has just begun its own fade in; this replaces it before the first frame.
		UI()->FadeTo(1.f, 0.f);
	}
	// A pending save is applied after all BeginPlay calls of this frame: look at the flags afterwards.
	GetWorldTimerManager().SetTimerForNextTick(this, &ABSDemoDirector::Begin);
}

void ABSDemoDirector::EndPlay(const EEndPlayReason::Type Reason)
{
	GetWorldTimerManager().ClearAllTimersForObject(this);
	Super::EndPlay(Reason);
}

void ABSDemoDirector::Begin()
{
	const EStep First = BSLogic::DemoFlow::Resolve(GatherFlags(), bHospital);
	EnforceWorld();
	EnterStep(First);
	GetWorldTimerManager().SetTimer(UpdateTimer, this, &ABSDemoDirector::Update, BSDemo::Interval, true);
}

void ABSDemoDirector::Update()
{
	// A dead player changes nothing; the save brings him back.
	if (!Player() || Player()->GetHealth() <= 0.f)
	{
		return;
	}
	StepTime += BSDemo::Interval;
	PhaseTime += BSDemo::Interval;
	const EStep Next = BSLogic::DemoFlow::Resolve(GatherFlags(), bHospital);
	if (Next != Step)
	{
		EnterStep(Next);
	}
	UpdateStep();
	UpdateHints();
}

BSLogic::DemoFlags ABSDemoDirector::GatherFlags()
{
	const ABSPlayerCharacter* Aras = Player();
	const UBSInventoryComponent* Bag = Aras ? Aras->GetInventory() : nullptr;
	// What he carries counts as found, whatever happened to the trigger.
	if (Bag && Bag->HasItem(TEXT("Flashlight"))) { Mark(BSFlags::HasFlashlight); }
	if (Bag && Bag->HasItem(TEXT("BoothKey"))) { Mark(BSFlags::BoothSearched); }
	if (Bag && Bag->HasItem(TEXT("Fuse10A"))) { Mark(BSStoryFlags::HasFuse); }
	if (bHospital && AreaOfPlayer() == TEXT("SecurityRoom")) { Mark(BSStoryFlags::SecurityReached); }

	BSLogic::DemoFlags F;
	F.bCarStopped = Has(BSFlags::CarStopped);
	F.bLeftCar = Has(BSFlags::LeftCar);
	F.bHasFlashlight = Has(BSFlags::HasFlashlight);
	F.bGateReached = Has(BSFlags::GateReached);
	F.bBoothSearched = Has(BSFlags::BoothSearched);
	F.bUsedSideEntrance = Has(BSStoryFlags::UsedSideEntrance);
	F.bEnteredHospital = Has(BSFlags::EnteredHospital);
	F.bRegisterRead = Has(BSFlags::RegisterRead);
	F.bSecurityReached = Has(BSStoryFlags::SecurityReached);
	F.bCameraReveal = Has(BSFlags::CameraReveal);
	F.bHasFuse = Has(BSStoryFlags::HasFuse);
	F.bPowerRestored = Has(BSFlags::PowerRestored);
	F.bChaseSurvived = Has(BSFlags::ChaseSurvived);
	F.bCorridorChanged = Has(BSFlags::CorridorChanged);
	F.bPhotoFound = Has(BSFlags::PhotoFound);
	F.bComplete = Has(BSFlags::DemoComplete);
	return F;
}

void ABSDemoDirector::EnforceWorld()
{
	if (!bHospital)
	{
		return;
	}
	if (UBSPowerSubsystem* Supply = Power())
	{
		const bool bOn = !Has(BSFlags::PowerLost) || Has(BSFlags::PowerRestored);
		for (const FName& Circuit : BSDemo::Circuits)
		{
			if (Supply->IsCircuitPowered(Circuit) != bOn) { Supply->SetCircuitPowered(Circuit, bOn); }
		}
	}
	if (UBSVariantSubsystem* Variants = GetWorld()->GetSubsystem<UBSVariantSubsystem>())
	{
		const bool bChanged = Has(BSFlags::CorridorChanged);
		Variants->SetVariantActive(BSDemo::Before, !bChanged);
		Variants->SetVariantActive(BSDemo::Changed, bChanged);
	}
	if (ABSDoorActor* Ward = FindDoor(TEXT("Door_Ward")))
	{
		// The ward stays shut until the cameras have shown what walks there.
		Ward->SetLocked(!Has(BSFlags::CameraReveal));
	}
	ABSDoorActor* Side = FindDoor(TEXT("Door_SideEntrance"));
	if (Side && Has(BSFlags::EnteredHospital) && !Side->IsLocked())
	{
		Side->Close(false);
		After(2.f, [this]()
		{
			ABSDoorActor* Door = FindDoor(TEXT("Door_SideEntrance"));
			if (Door && !Door->IsOpen()) { Door->SetLocked(true); }
		});
	}
	// Somebody who starts in the middle needs light.
	if (Player() && !Player()->GetFlashlight()->IsOwned())
	{
		Give(TEXT("Flashlight"));
	}
}

// ------------------------------------------------------------------------------------------- steps

void ABSDemoDirector::EnterStep(EStep NewStep)
{
	UE_LOG(LogBlindSpot, Log, TEXT("Demo step %d -> %d"), static_cast<int32>(Step), static_cast<int32>(NewStep));
	Step = NewStep;
	StepTime = PhaseTime = 0.f;
	Phase = 0;
	// Random horror events only where the scene leaves room for them.
	bool bQuiet = true;
	switch (Step)
	{
	case EStep::Drive:
		LockInput(true);
		if (Horror()) { Horror()->SetAmbienceOverride(TEXT("CarInterior")); }
		break;
	case EStep::LeaveCar:
		LockInput(false);
		if (UI()) { UI()->FadeTo(0.f, 1.f); }
		Objective(TEXT("Obj_LeaveCar"));
		After(1.6f, [this]() { Say(TEXT("Sub_TreeOnRoad"), 4.5f); });
		break;
	case EStep::GetFlashlight:
		// Also reached straight from the drive when a map has no car.
		LockInput(false);
		if (UI()) { UI()->FadeTo(0.f, 1.f); }
		Objective(TEXT("Obj_GetFlashlight"));
		break;
	case EStep::FollowPath:
		LockInput(false);
		Objective(TEXT("Obj_FollowPath"));
		After(1.5f, [this]() { Say(TEXT("Sub_PathThere"), 4.f); });
		bQuiet = false;
		break;
	case EStep::FindWayIn:
		Objective(TEXT("Obj_FindWayIn"));
		bQuiet = false;
		break;
	case EStep::EnterSide:
		Objective(TEXT("Obj_EnterHospital"));
		bQuiet = false;
		break;
	case EStep::TravelToHospital:
		EnterHospital();
		break;
	case EStep::EnterHospital:
		Objective(TEXT("Obj_ExploreLobby"));
		break;
	case EStep::ExploreLobby:
		Objective(TEXT("Obj_ExploreLobby"));
		bQuiet = false;
		break;
	case EStep::ReachSecurity:
		Objective(TEXT("Obj_ReachSecurity"));
		bQuiet = false;
		break;
	case EStep::CheckCameras:
		Objective(TEXT("Obj_CheckCameras"));
		CameraSeconds = 0.f;
		break;
	case EStep::Chase:
		CalmSeconds = SeenSeconds = 0.f;
		LastDismiss = -100.f;
		break;
	case EStep::LeaveRoom:
	case EStep::FollowPhoto:
		// FollowPhoto announces itself when he steps out and sees it.
		Objective(TEXT("Obj_LeaveRoom"));
		break;
	case EStep::Finale:
		StartFinale();
		break;
	case EStep::Done:
		if (bHospital && !bFinaleRunning && UI()) { UI()->ShowDemoComplete(); }
		break;
	case EStep::FindFuse:
	case EStep::RestorePower:
		// The objective follows once the lights are out.
		break;
	}
	Suspend(bQuiet);
}

void ABSDemoDirector::UpdateStep()
{
	// The sound of the cabin ends when he gets out.
	if (!bHospital && Horror() && Step != EStep::Drive && !Player()->IsSeated())
	{
		Horror()->SetAmbienceOverride(NAME_None);
	}
	switch (Step)
	{
	case EStep::Drive: UpdateDrive(); break;
	case EStep::LeaveCar: UpdateLeaveCar(); break;
	case EStep::GetFlashlight: UpdateFlashlight(); break;
	case EStep::FollowPath: UpdateForestPath(); break;
	case EStep::FindWayIn:
	case EStep::EnterSide: UpdateWindowFigure(); UpdateWayIn(); break;
	case EStep::EnterHospital: UpdateEntrance(); break;
	case EStep::ExploreLobby:
	case EStep::ReachSecurity: UpdateLobby(); break;
	case EStep::CheckCameras: UpdateLobby(); UpdateCameras(); break;
	case EStep::FindFuse:
	case EStep::RestorePower: UpdateFuse(); break;
	case EStep::Chase: UpdateChase(); break;
	case EStep::LeaveRoom: UpdateLeaveRoom(); break;
	case EStep::FollowPhoto: UpdatePhoto(); break;
	default: break;
	}
}

void ABSDemoDirector::UpdateHints()
{
	const FName Current = Story() ? Story()->GetCurrentObjective() : NAME_None;
	const FBSObjectiveRow* Row = UBSObjectiveSubsystem::FindRow(Current);
	if (Current != HintedObjective)
	{
		HintedObjective = Current;
		ObjectiveTime = 0.f;
		NextHint = Row ? Row->HintSeconds : 0.f;
	}
	ObjectiveTime += BSDemo::Interval;
	if (!Row || Row->HintKey.IsNone() || NextHint <= 0.f || ObjectiveTime < NextHint || IsMenuOpen() || (Horror() && Horror()->IsBeingChased()))
	{
		return;
	}
	NextHint = ObjectiveTime + Row->HintSeconds * 2.f;
	Say(Row->HintKey, 5.f);
}

// ------------------------------------------------------------------------------------------- scene 1: drive

void ABSDemoDirector::UpdateDrive()
{
	ABSVehicleActor* Car = Index() ? Index()->FindOf<ABSVehicleActor>(TEXT("Car")) : nullptr;
	const auto NextPhase = [this](int32 NewPhase) { Phase = NewPhase; PhaseTime = 0.f; };
	switch (Phase)
	{
	case 0:
		// Black: rain on the roof, the engine, his voice.
		Say(TEXT("Sub_Intro_1"), 4.f);
		NextPhase(1);
		break;
	case 1:
		if (PhaseTime >= 4.2f)
		{
			if (UI()) { UI()->FadeTo(0.f, 4.f); }
			LockInput(false);
			NextPhase(2);
		}
		break;
	case 2:
		if (PhaseTime >= 5.f)
		{
			Say(TEXT("Sub_Intro_2"), 5.f);
			NextPhase(3);
		}
		break;
	case 3:
		// The bolt that shows the hospital on the hill.
		if (PhaseTime >= 4.5f)
		{
			BSDemo::Lightning(GetWorld(), 900.f);
			After(1.4f, [this]() { Say(TEXT("Sub_HospitalSeen"), 3.5f); });
			NextPhase(4);
		}
		break;
	default:
		break;
	}

	// The car sets Demo.CarStopped itself. These two cases only help a map with a missing or stuck car.
	if (!Car)
	{
		if (StepTime > 10.f)
		{
			Mark(BSFlags::CarStopped);
			Mark(BSFlags::LeftCar);
		}
	}
	else if (!Car->IsDriving() && StepTime > 14.f)
	{
		if (Phase < 100)
		{
			Car->StartDrive();
			NextPhase(100);
		}
		else if (PhaseTime > 6.f)
		{
			Mark(BSFlags::CarStopped);
		}
	}
}

// ------------------------------------------------------------------------------------------- scene 2: fallen tree

void ABSDemoDirector::UpdateLeaveCar()
{
	if (Phase == 0 && StepTime > 7.f)
	{
		Phase = 1;
		BSDemo::Lightning(GetWorld(), 1500.f);
	}
	// Standing outside counts, however he got there.
	if (!Player()->IsSeated() && StepTime > 3.f)
	{
		Mark(BSFlags::LeftCar);
	}
}

void ABSDemoDirector::UpdateFlashlight()
{
	if (Phase == 0 && StepTime > 6.f)
	{
		Phase = 1;
		Say(TEXT("Sub_NeedLight"), 4.f);
	}
	if (StepTime > 15.f && !(Index() && Index()->Find(TEXT("Pickup_Flashlight"))))
	{
		UE_LOG(LogBlindSpot, Warning, TEXT("Demo: no Pickup_Flashlight in this map; the flashlight is handed out."));
		Give(TEXT("Flashlight"));
		Mark(BSFlags::HasFlashlight);
	}
}

// ------------------------------------------------------------------------------------------- scene 3: forest path

bool ABSDemoDirector::PlaceCreature(std::initializer_list<const TCHAR*> Markers)
{
	UBSSceneIndex* Scene = Index();
	ABSCreatureCharacter* Witness = Scene ? Scene->GetCreature(true) : nullptr;
	ABSCreatureAIController* Mind = Witness ? Witness->GetCreatureController() : nullptr;
	if (!Mind || Witness->IsPosed())
	{
		return false;
	}
	for (const TCHAR* Name : Markers)
	{
		FTransform Floor;
		if (Scene->GetMarker(Name, Floor) && Mind->EmergeAt(Floor, EBSCreatureState::Observe))
		{
			Mind->SetHold(true, BSDemo::Reason);
			return true;
		}
	}
	return false;
}

void ABSDemoDirector::ReleaseCreature()
{
	if (ABSCreatureAIController* Mind = Brain())
	{
		Mind->SetHold(false, BSDemo::Reason);
		// In view it turns and walks away; it never vanishes before his eyes.
		Mind->ForceDisappear();
	}
}

void ABSDemoDirector::UpdateForestPath()
{
	// Steps behind him that go on for a moment after he has stopped.
	if (Has(BSStoryFlags::PathSteps) && !Has(BSStoryFlags::PathStepsDone))
	{
		PathStepsTime += BSDemo::Interval;
		if ((Horror() && Horror()->TryTriggerEvent(TEXT("HE_StepsBehind"), true)) || PathStepsTime > 30.f)
		{
			Mark(BSStoryFlags::PathStepsDone);
		}
	}

	if (Has(BSFlags::ForestFigureSeen))
	{
		return;
	}
	// The figure is there long before he reaches the place, put down behind trees while he cannot see it.
	if (!bForestFigurePlaced && (Has(BSStoryFlags::PathStarted) || Has(BSStoryFlags::PathSteps) || Has(BSStoryFlags::PathFigure)))
	{
		if (Brain()) { Brain()->SetAggression(0.f); }
		bForestFigurePlaced = PlaceCreature({ TEXT("Mark_ForestFigure"), TEXT("Mark_ForestFigure_2") });
	}
	if (!Has(BSStoryFlags::PathFigure) || bForestFigureLeaving)
	{
		return;
	}
	ForestFigureTime += BSDemo::Interval;
	const ABSCreatureCharacter* Witness = Creature();
	if (!bForestFigurePlaced)
	{
		// No marker, or it was in sight all the time. Give it a while, then go on without.
		if (ForestFigureTime > 20.f) { Mark(BSFlags::ForestFigureSeen); }
		return;
	}
	if (!Witness || !Witness->IsPresent())
	{
		Mark(BSFlags::ForestFigureSeen);
		return;
	}
	const bool bNear = FVector::Dist(Witness->GetActorLocation(), Player()->GetActorLocation()) < 1100.0;
	const bool bVisible = Witness->IsVisibleToPlayer();
	if (bVisible || bNear || ForestFigureTime > 25.f)
	{
		bForestFigureLeaving = true;
		Mark(BSFlags::ForestFigureSeen);
		if (bVisible)
		{
			BSDemo::Lightning(GetWorld(), 500.f);
			if (Horror()) { Horror()->NotifyCreatureEncounter(); }
			if (Audio()) { Audio()->DuckAmbience(0.35f, 3.f); }
			After(4.f, [this]() { Say(TEXT("Sub_WhoIsThere"), 3.f); });
		}
		After(bNear ? 0.3f : 1.8f, [this]() { ReleaseCreature(); });
	}
}

// ------------------------------------------------------------------------------------------- scene 4: gate and window

void ABSDemoDirector::SetWindowLamp(bool bOn)
{
	const AActor* Lamp = Index() ? Index()->Find(TEXT("Light_UpperWindow")) : nullptr;
	if (!Lamp)
	{
		return;
	}
	TArray<ULightComponent*> Lights;
	Lamp->GetComponents(Lights);
	for (ULightComponent* Light : Lights)
	{
		Light->SetVisibility(bOn);
	}
}

void ABSDemoDirector::UpdateWindowFigure()
{
	constexpr int32 Over = 9;
	if (Has(BSFlags::WindowFigureSeen))
	{
		if (WindowPhase != Over)
		{
			// After a load the window has to be dark.
			WindowPhase = Over;
			SetWindowLamp(false);
		}
		return;
	}
	FTransform Place;
	UBSSceneIndex* Scene = Index();
	ABSCreatureCharacter* Witness = Scene ? Scene->GetCreature(true) : nullptr;
	if (!Witness || !Scene->GetMarker(TEXT("Mark_UpperWindow"), Place))
	{
		return;
	}
	WindowTime += BSDemo::Interval;
	const bool bInSight = UBSSceneIndex::IsFigureVisibleToPlayer(GetWorld(), Place.GetLocation(), ABSCreatureCharacter::BodyHeight, Witness);
	const auto IsFree = [Witness]() { return !Witness->IsPosed() && Witness->GetPresenceMode() == EBSCreaturePresence::Hidden; };
	switch (WindowPhase)
	{
	case 0:
		if (!IsFree())
		{
			break;
		}
		// In sight: the lamp goes out first, and when it comes back somebody stands there.
		if (bInSight) { SetWindowLamp(false); }
		else { Witness->SetPosed(Place, EBSCreatureAnim::Observe, EBSCreaturePresence::Present); }
		WindowPhase = bInSight ? 1 : 2;
		WindowTime = WindowSeen = 0.f;
		break;
	case 1:
		if (WindowTime > 1.4f)
		{
			const bool bPlaced = IsFree();
			if (bPlaced) { Witness->SetPosed(Place, EBSCreatureAnim::Observe, EBSCreaturePresence::Present); }
			SetWindowLamp(true);
			WindowPhase = bPlaced ? 2 : 0;
			WindowTime = WindowSeen = 0.f;
		}
		break;
	case 2:
	{
		const FVector Chest = Place.GetLocation() + FVector(0.0, 0.0, 150.0);
		const bool bLooking = bInSight && UBSSceneIndex::GetViewAngle(GetWorld(), Chest) < 13.f && FVector::Dist(Chest, Player()->GetActorLocation()) < 9000.0;
		WindowSeen += bLooking ? BSDemo::Interval : 0.f;
		if (WindowSeen >= 1.4f)
		{
			// The light goes out. That is all.
			SetWindowLamp(false);
			if (Witness->IsPosed()) { Witness->ClearPose(); }
			Mark(BSFlags::WindowFigureSeen);
			if (Horror()) { Horror()->AddTension(12.f, TEXT("WindowFigure")); Horror()->NotifyScripted(false); }
			After(1.6f, [this]() { Say(TEXT("Sub_WindowFigure"), 3.5f); });
			WindowPhase = Over;
		}
		break;
	}
	default:
		break;
	}
}

void ABSDemoDirector::UpdateWayIn()
{
	if (Step == EStep::FindWayIn)
	{
		const bool bAtMainDoor = DistanceTo(TEXT("Door_MainEntrance")) < 350.f;
		if (Phase == 0 && (bAtMainDoor || AreaOfPlayer() == TEXT("GuardBooth") || StepTime > 60.f))
		{
			Phase = 1;
			Objective(TEXT("Obj_SearchBooth"));
			if (bAtMainDoor) { Say(TEXT("Sub_MainDoorLocked"), 4.f); }
		}
		if (StepTime > 90.f && !(Index() && Index()->Find(TEXT("Pickup_BoothKey"))))
		{
			UE_LOG(LogBlindSpot, Warning, TEXT("Demo: no Pickup_BoothKey in this map; the key is handed out."));
			Give(TEXT("BoothKey"));
			Mark(BSFlags::BoothSearched);
		}
		return;
	}
	// EnterSide. Without a trigger behind the door it is enough to stand at the open door.
	const ABSDoorActor* Side = FindDoor(TEXT("Door_SideEntrance"));
	const bool bHasTrigger = Index() && Index()->Find(TEXT("Trig_EnterHospital"));
	const bool bAtDoor = !bHasTrigger && DistanceTo(TEXT("Door_SideEntrance")) < 180.f && (!Side || Side->IsOpen());
	AtSideDoor = bAtDoor ? AtSideDoor + BSDemo::Interval : 0.f;
	if (AtSideDoor > 1.f)
	{
		Mark(BSStoryFlags::UsedSideEntrance);
	}
}

void ABSDemoDirector::EnterHospital()
{
	UBSGameInstance* Game = Cast<UBSGameInstance>(GetGameInstance());
	if (bTravelStarted || !Game)
	{
		return;
	}
	bTravelStarted = true;
	if (Creature() && Creature()->IsPosed()) { Creature()->ClearPose(); }
	Game->TravelToMap(TEXT("L_Hospital"), TEXT("CP_Lobby"));
}

// ------------------------------------------------------------------------------------------- scene 5: lobby

void ABSDemoDirector::UpdateEntrance()
{
	ABSDoorActor* Side = FindDoor(TEXT("Door_SideEntrance"));
	switch (Phase)
	{
	case 0:
		if (Has(BSStoryFlags::LobbyIn) || StepTime > 25.f || (StepTime > 3.f && Side && DistanceTo(TEXT("Door_SideEntrance")) > 420.f))
		{
			if (Side && Side->IsOpen())
			{
				if (Audio()) { Audio()->PlayCueAt(TEXT("Air_Rush"), Side->GetActorLocation(), 0.8f); }
				After(0.5f, [this]()
				{
					if (ABSDoorActor* Door = FindDoor(TEXT("Door_SideEntrance"))) { Door->Close(true); }
				});
				if (Horror()) { Horror()->AddTension(16.f, TEXT("EntranceDoor")); Horror()->NotifyScripted(true); }
			}
			Phase = 1;
			PhaseTime = 0.f;
		}
		break;
	case 1:
		if (!Side || (PhaseTime > 1.6f && !Side->IsOpen()) || PhaseTime > 12.f)
		{
			if (Side && !Side->IsOpen()) { Side->SetLocked(true); }
			Phase = 2;
			PhaseTime = 0.f;
		}
		else if (PhaseTime > 4.f && FMath::Fmod(PhaseTime, 3.f) < BSDemo::Interval)
		{
			// Something was in the way.
			Side->Close(true);
		}
		break;
	case 2:
		if (PhaseTime > 1.4f)
		{
			Say(TEXT("Sub_DoorLocked"), 3.5f);
			Mark(BSFlags::EnteredHospital);
			Save(TEXT("CP_Lobby"));
			Phase = 3;
		}
		break;
	default:
		break;
	}
}

void ABSDemoDirector::UpdateLobby()
{
	// His own name in the register of 1998. The thought comes after the book is closed.
	if (Has(BSFlags::RegisterRead) && !Has(BSDemo::RegisterThought) && !IsMenuOpen())
	{
		Mark(BSDemo::RegisterThought);
		After(1.2f, [this]() { Say(TEXT("Sub_RegisterName"), 5.f); });
		if (Horror()) { Horror()->AddTension(8.f, TEXT("Register")); }
	}
	// Missing the register must not hold him up.
	if (Step == EStep::ExploreLobby && StepTime > 150.f)
	{
		Objective(TEXT("Obj_ReachSecurity"));
	}
}

// ------------------------------------------------------------------------------------------- scene 6: cameras

void ABSDemoDirector::UpdateCameras()
{
	ABSSecurityMonitor* Monitor = Index() ? Index()->FindOf<ABSSecurityMonitor>(TEXT("Monitor_Main")) : nullptr;
	if (Phase == 0)
	{
		Phase = 1;
		// The monitor needs the body of the creature: nothing else may hold it now.
		ABSCreatureCharacter* Witness = Index() ? Index()->GetCreature(true) : nullptr;
		if (Witness && Witness->IsPresent() && !Witness->IsPosed()) { ReleaseCreature(); }
		Save(TEXT("CP_Security"));
	}
	const bool bInRoom = AreaOfPlayer() == TEXT("SecurityRoom") || DistanceTo(TEXT("Monitor_Main")) < 400.f;
	if (!bInRoom)
	{
		return;
	}
	// The monitor reveals by itself once every camera has been seen. Later: as soon as he looks at the screen at all.
	CameraSeconds += BSDemo::Interval;
	if (Monitor && CameraSeconds > 75.f && Monitor->IsWatched() && Monitor->TriggerReveal())
	{
		return;
	}
	if (CameraSeconds > (Monitor ? 210.f : 25.f) && !(Monitor && Monitor->TriggerReveal()))
	{
		UE_LOG(LogBlindSpot, Warning, TEXT("Demo: the monitor could not show the figure; the scene goes on without it."));
		Mark(BSFlags::CameraReveal);
	}
}

// ------------------------------------------------------------------------------------------- scene 7: blackout and fuse

void ABSDemoDirector::StartPowerCut()
{
	bPowerCutRunning = true;
	if (Audio())
	{
		Audio()->DuckAmbience(0.1f, 6.f);
		Audio()->PlayCue2D(TEXT("Power_Down"), 1.f);
	}
	// The darkness comes out of the ward, crosses the lobby and reaches him last.
	FTransform End;
	const bool bMarker = Index() && Index()->GetMarker(TEXT("Mark_CorridorEnd"), End);
	const FVector Origin = bMarker ? End.GetLocation() : Player()->GetActorLocation() + FVector(4000.0, 0.0, 0.0);
	float Delay = 0.f;
	for (const FName& Circuit : BSDemo::Circuits)
	{
		After(Delay, [this, Circuit, Origin]()
		{
			if (Power()) { Power()->BeginBlackout(Circuit, Origin, 0.05f); }
		});
		Delay += 0.9f;
	}
	if (Horror()) { Horror()->AddTension(18.f, TEXT("PowerCut")); Horror()->NotifyScripted(false); }
	After(Delay, [this]() { Mark(BSFlags::PowerLost); });
	After(5.f, [this]() { Say(TEXT("Sub_PowerOut"), 4.5f); });
}

void ABSDemoDirector::UpdateFuse()
{
	if (!Has(BSFlags::PowerLost))
	{
		if (bPowerCutRunning)
		{
			return;
		}
		// First he turns round to an empty room. Then the light goes.
		const ABSCreatureCharacter* Witness = Creature();
		const bool bOnScreen = Witness && Witness->GetPresenceMode() == EBSCreaturePresence::CaptureOnly;
		if (bOnScreen && StepTime < 25.f)
		{
			PhaseTime = 0.f;
		}
		else if (PhaseTime > 3.5f)
		{
			StartPowerCut();
		}
		return;
	}
	if (Phase == 0)
	{
		Phase = 1;
		PhaseTime = 0.f;
		if (ABSDoorActor* Ward = FindDoor(TEXT("Door_Ward"))) { Ward->SetLocked(false); }
	}
	const bool bHasFuse = Step == EStep::RestorePower;
	Objective(bHasFuse ? FName(TEXT("Obj_RestorePower")) : FName(TEXT("Obj_FindFuse")));
	Suspend(PhaseTime < 8.f);

	if (!bHasFuse && PhaseTime > 45.f && !(Index() && Index()->Find(TEXT("Pickup_Fuse10A"))))
	{
		UE_LOG(LogBlindSpot, Warning, TEXT("Demo: no Pickup_Fuse10A in this map; the fuse is handed out."));
		Give(TEXT("Fuse10A"));
		Mark(BSStoryFlags::HasFuse);
	}
	if (bHasFuse && PhaseTime > 30.f && !(Index() && Index()->Find(TEXT("Puzzle_FusePanel"))))
	{
		UE_LOG(LogBlindSpot, Warning, TEXT("Demo: no Puzzle_FusePanel in this map; the power comes back by itself."));
		Mark(BSFlags::PowerRestored);
	}
}

// ------------------------------------------------------------------------------------------- scene 7: chase

void ABSDemoDirector::UpdateChase()
{
	ABSCreatureCharacter* Witness = Creature();
	ABSCreatureAIController* Mind = Brain();
	switch (Phase)
	{
	case 0:
		// The panel switches its own circuit; the rest of the building follows.
		for (const FName& Circuit : BSDemo::Circuits)
		{
			if (Power() && !Power()->IsCircuitPowered(Circuit)) { Power()->SetCircuitPowered(Circuit, true); }
		}
		if (Story()) { Story()->CompleteObjective(TEXT("Obj_RestorePower")); }
		// A figure left over from the search for the fuse.
		if (Witness && Witness->IsPosed()) { Witness->ClearPose(); }
		else if (Witness && Witness->IsPresent()) { ReleaseCreature(); }
		Phase = 1;
		PhaseTime = 0.f;
		break;
	case 1:
		if (PhaseTime > 1.6f)
		{
			// Dying from here on starts again at the panel.
			Save(TEXT("CP_PowerBack"));
			Phase = 2;
			PhaseTime = 0.f;
		}
		break;
	case 2:
		if (PhaseTime < 1.5f)
		{
			break;
		}
		if (PlaceCreature({ TEXT("Mark_CorridorEnd"), TEXT("Mark_CorridorEnd_2") })
			|| (PhaseTime > 25.f && Mind && Mind->EmergeSomewhereUnseen(EBSCreatureState::Observe)))
		{
			Phase = 3;
			PhaseTime = SeenSeconds = 0.f;
		}
		else if (PhaseTime > 60.f)
		{
			UE_LOG(LogBlindSpot, Warning, TEXT("Demo: the creature found no place to appear; the chase is skipped."));
			FinishChase();
		}
		break;
	case 3:
		// It stands at the end of the corridor and waits until he has seen it.
		if (!Witness || !Witness->IsPresent())
		{
			Phase = 2;
			PhaseTime = 0.f;
			break;
		}
		if (Witness->IsVisibleToPlayer())
		{
			if (SeenSeconds <= 0.f)
			{
				if (Horror()) { Horror()->NotifyCreatureEncounter(); }
				if (Audio()) { Audio()->DuckAmbience(0.1f, 3.f); }
			}
			SeenSeconds += BSDemo::Interval;
		}
		if (SeenSeconds >= 1.6f || PhaseTime > 70.f)
		{
			StartChase();
		}
		break;
	case 4:
	{
		if (!Witness || !Witness->IsPresent())
		{
			FinishChase();
			break;
		}
		const bool bHunting = Mind && Mind->IsHunting();
		CalmSeconds = bHunting ? 0.f : CalmSeconds + BSDemo::Interval;
		// It searches the room, does not find him, and goes. A long hunt ends too: it must stay beatable without a hiding place.
		const bool bSearchedEnough = CalmSeconds > (Player()->IsHidden_BS() ? 24.f : 38.f);
		const bool bTooLong = PhaseTime > 150.f && Mind && Mind->GetState() == EBSCreatureState::Chase;
		if ((bSearchedEnough || bTooLong) && PhaseTime - LastDismiss > 20.f)
		{
			LastDismiss = PhaseTime;
			ReleaseCreature();
		}
		break;
	}
	default:
		break;
	}
}

void ABSDemoDirector::StartChase()
{
	Phase = 4;
	PhaseTime = CalmSeconds = 0.f;
	LastDismiss = -100.f;
	Mark(BSFlags::ChaseStarted);
	Objective(TEXT("Obj_Hide"));
	Say(TEXT("Sub_Run"), 2.5f);
	ABSCreatureCharacter* Witness = Creature();
	ABSCreatureAIController* Mind = Brain();
	if (!Witness || !Mind)
	{
		return;
	}
	TArray<FVector> Points;
	for (const TCHAR* Name : { TEXT("Mark_207_Search_1"), TEXT("Mark_207_Search_2"), TEXT("Mark_207_Search_3") })
	{
		FTransform Floor;
		if (Index()->GetMarker(Name, Floor)) { Points.Add(Floor.GetLocation()); }
	}
	Mind->SetScriptedSearch(Points);
	// Fair first encounter: whoever hides unseen is not found. Being seen on the way in, or being too slow, is fatal.
	Mind->SetMercy(true);
	Mind->SetAggression(1.f);
	Mind->SetHold(false, BSDemo::Reason);
	Witness->PlayVoice(TEXT("Wit_Alert"));
	Mind->ForceChase(Player());
}

void ABSDemoDirector::FinishChase()
{
	Phase = 5;
	if (ABSCreatureAIController* Mind = Brain())
	{
		Mind->SetMercy(false);
		Mind->SetHold(false, BSDemo::Reason);
		Mind->SetScriptedSearch(TArray<FVector>());
	}
	if (Player()->GetReality()) { Player()->GetReality()->ApplyLoss(6.f, TEXT("FirstChase")); }
	Mark(BSFlags::ChaseSurvived);
	Save(TEXT("CP_AfterHide"));
}

// ------------------------------------------------------------------------------------------- scene 8: changed corridor

void ABSDemoDirector::SwapCorridor()
{
	if (UBSVariantSubsystem* Variants = GetWorld()->GetSubsystem<UBSVariantSubsystem>())
	{
		Variants->SetVariantActive(BSDemo::Before, false);
		Variants->SetVariantActive(BSDemo::Changed, true);
	}
	Mark(BSFlags::CorridorChanged);
}

void ABSDemoDirector::UpdateLeaveRoom()
{
	const UBSVariantSubsystem* Variants = GetWorld()->GetSubsystem<UBSVariantSubsystem>();
	if (Phase != 0)
	{
		return;
	}
	const bool bInRoom = Player()->IsHidden_BS() || AreaOfPlayer() == TEXT("PatientRoom");
	if (!bRoomDoorShut && bInRoom && StepTime > 1.f)
	{
		// It pulls the door shut on its way out. From the wardrobe he only hears it, and the corridor is out of sight.
		bRoomDoorShut = true;
		ABSDoorActor* Room = FindDoor(TEXT("Door_207"));
		if (Room && Room->IsOpen() && DistanceTo(TEXT("Door_207")) < 700.f && !UBSSceneIndex::IsPointVisibleToPlayer(GetWorld(), Room->GetActorLocation() + FVector(0.0, 0.0, 100.0), Room))
		{
			Room->Close(false);
		}
	}
	if (!Variants || (Variants->IsVariantSafeToSwap(BSDemo::Before) && Variants->IsVariantSafeToSwap(BSDemo::Changed)))
	{
		SwapCorridor();
	}
	else if (StepTime > (bInRoom ? 45.f : 8.f) && !Player()->IsHidden_BS() && !IsMenuOpen())
	{
		// He stands in the corridor or keeps it in sight. Then he loses a piece of time instead.
		Phase = 1;
		LoseTime();
	}
}

void ABSDemoDirector::LoseTime()
{
	LockInput(true);
	Player()->GetFlashlight()->TriggerMalfunction(3.f);
	if (Audio())
	{
		Audio()->DuckAmbience(0.05f, 3.f);
		Audio()->StartLoop(TEXT("Wit_LowRumble"), 0.2f);
	}
	if (UI()) { UI()->FadeTo(1.f, 0.25f); }
	After(1.4f, [this]()
	{
		for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
		{
			if (It->PlayerStartTag == TEXT("CP_AfterHide"))
			{
				Player()->TeleportTo(It->GetActorLocation(), It->GetActorRotation());
				if (AController* Controller = Player()->GetController()) { Controller->SetControlRotation(It->GetActorRotation()); }
				break;
			}
		}
		SwapCorridor();
	});
	After(2.4f, [this]()
	{
		if (Audio()) { Audio()->StopLoop(TEXT("Wit_LowRumble"), 1.5f); }
		if (UI()) { UI()->FadeTo(0.f, 2.f); }
		LockInput(false);
		Say(TEXT("Sub_LostTime"), 3.5f);
		if (Player()->GetReality()) { Player()->GetReality()->ApplyLoss(8.f, TEXT("LostTime")); }
	});
}

void ABSDemoDirector::UpdatePhoto()
{
	const bool bOut = AreaOfPlayer() == TEXT("WardCorridor") || StepTime > 45.f;
	if (Phase == 0 && !Player()->IsHidden_BS() && bOut)
	{
		Phase = 1;
		PhaseTime = 0.f;
		Objective(TEXT("Obj_FollowPhoto"));
		Say(TEXT("Sub_CorridorChanged"), 4.5f);
		if (Horror()) { Horror()->AddTension(20.f, TEXT("CorridorChanged")); }
	}
	if (Phase == 1 && PhaseTime > 25.f && !(Index() && Index()->Find(TEXT("Photo_Child"))))
	{
		UE_LOG(LogBlindSpot, Warning, TEXT("Demo: no Photo_Child in this map; the ending starts without it."));
		Mark(BSFlags::PhotoFound);
	}
}

void ABSDemoDirector::StartFinale()
{
	if (bFinaleRunning)
	{
		return;
	}
	if (IsMenuOpen())
	{
		// He is still holding the photo.
		After(0.4f, [this]() { StartFinale(); });
		return;
	}
	bFinaleRunning = true;
	if (Story()) { Story()->SetObjective(NAME_None); }
	if (Audio()) { Audio()->DuckAmbience(0.12f, 20.f); }

	const FName Voice(TEXT("Vo_Announcement_Aras"));
	const bool bVoice = Audio() && Audio()->HasCue(Voice);
	const float Length = bVoice ? FMath::Max(3.5f, Audio()->GetCueDuration(Voice)) : 5.f;
	const float Start = 2.4f;
	After(Start, [this, Voice, bVoice]()
	{
		if (!bVoice)
		{
			Say(TEXT("Sub_Vo_Announcement_Aras"), 5.f);
			return;
		}
		// The caption belongs to the cue.
		const AActor* Speaker = Index() ? Index()->Find(TEXT("Speaker_Ward")) : nullptr;
		Audio()->PlayCueAt(Voice, Speaker ? Speaker->GetActorLocation() : Player()->GetPawnViewLocation() + FVector(0.0, 0.0, 180.0), 1.f);
	});
	const float Dark = Start + Length + 0.8f;
	After(Dark, [this]()
	{
		// The last lamps die toward him.
		const FVector Far = Player()->GetActorLocation() + Player()->GetActorForwardVector() * 3000.0;
		for (const FName& Circuit : BSDemo::Circuits)
		{
			if (Power()) { Power()->BeginBlackout(Circuit, Far, 0.07f); }
		}
		if (Audio()) { Audio()->PlayCue2D(TEXT("Power_Down"), 0.9f); }
	});
	After(Dark + 1.8f, [this]()
	{
		LockInput(true);
		Player()->GetFlashlight()->TriggerMalfunction(20.f);
	});
	After(Dark + 2.6f, [this]()
	{
		if (UI()) { UI()->FadeTo(1.f, 0.8f); }
		if (Audio())
		{
			// Right behind his ear, in the dark.
			const FVector Place = Player()->GetPawnViewLocation() - Player()->GetActorForwardVector() * 60.0;
			const TWeakObjectPtr<UAudioComponent> Breath = Audio()->PlayCueAt(TEXT("Wit_Breath"), Place, 0.9f);
			After(3.2f, [this, Breath]() { if (Audio() && Breath.IsValid()) { Audio()->StopComponent(Breath.Get(), 0.05f); } });
		}
	});
	After(Dark + 6.4f, [this]()
	{
		if (Audio())
		{
			Audio()->SetAmbience(NAME_None);
			Audio()->PlayCue2D(TEXT("Mus_End"), 1.f);
		}
		if (UI()) { UI()->ShowTitleCard(TEXT("Title_Game"), TEXT("Title_GameSub"), 7.f); }
	});
	After(Dark + 14.4f, [this]()
	{
		Mark(BSFlags::DemoComplete);
		if (UI()) { UI()->ShowDemoComplete(); }
	});
}

// ------------------------------------------------------------------------------------------- tools

bool ABSDemoDirector::Has(FName Flag) const
{
	return BSWorld::HasStoryFlag(this, Flag);
}

void ABSDemoDirector::Mark(FName Flag)
{
	if (!Has(Flag))
	{
		BSWorld::SetStoryFlag(this, Flag);
	}
}

void ABSDemoDirector::After(float Seconds, TFunction<void()> Action)
{
	// One-shot timers need no handle: EndPlay clears every timer of this object.
	FTimerHandle Unused;
	GetWorldTimerManager().SetTimer(Unused, FTimerDelegate::CreateWeakLambda(this, [this, Action = MoveTemp(Action)]()
	{
		if (Player()) { Action(); }
	}), FMath::Max(0.01f, Seconds), false);
}

void ABSDemoDirector::Say(FName Key, float Seconds)
{
	if (UI()) { UI()->ShowSubtitle(Key, Seconds); }
}

void ABSDemoDirector::Objective(FName Id)
{
	if (Story()) { Story()->SetObjective(Id); }
}

void ABSDemoDirector::Suspend(bool bSuspended)
{
	if (Horror()) { Horror()->SetSuspended(bSuspended, BSDemo::Reason); }
}

void ABSDemoDirector::Save(FName Checkpoint)
{
	if (UBSSaveSubsystem* Saves = BSWorld::GameSubsystem<UBSSaveSubsystem>(this))
	{
		Saves->AutoSave(Checkpoint);
	}
}

void ABSDemoDirector::LockInput(bool bLocked)
{
	if (Player()) { Player()->SetInputLocked(bLocked, BSDemo::Reason); }
}

bool ABSDemoDirector::Give(FName ItemId)
{
	UBSInventoryComponent* Bag = Player() ? Player()->GetInventory() : nullptr;
	return Bag && (Bag->HasItem(ItemId) || Bag->AddItem(ItemId, 1));
}

FName ABSDemoDirector::AreaOfPlayer() const
{
	const UBSVariantSubsystem* Variants = GetWorld()->GetSubsystem<UBSVariantSubsystem>();
	return Variants ? Variants->GetPlayerArea() : NAME_None;
}

float ABSDemoDirector::DistanceTo(FName Tag) const
{
	const AActor* Target = Index() ? Index()->Find(Tag) : nullptr;
	return Target && Player() ? static_cast<float>(FVector::Dist(Target->GetActorLocation(), Player()->GetActorLocation())) : TNumericLimits<float>::Max();
}

bool ABSDemoDirector::IsMenuOpen() const
{
	return UI() && UI()->IsAnyMenuOpen();
}

ABSDoorActor* ABSDemoDirector::FindDoor(FName Tag) const
{
	return Index() ? Index()->FindOf<ABSDoorActor>(Tag) : nullptr;
}

ABSPlayerCharacter* ABSDemoDirector::Player() const { return BSWorld::GetPlayer(this); }
UBSSceneIndex* ABSDemoDirector::Index() const { return UBSSceneIndex::Get(this); }
ABSCreatureCharacter* ABSDemoDirector::Creature() const { return Index() ? Index()->GetCreature(false) : nullptr; }
ABSCreatureAIController* ABSDemoDirector::Brain() const { return Creature() ? Creature()->GetCreatureController() : nullptr; }
UBSAudioSubsystem* ABSDemoDirector::Audio() const { return BSWorld::GameSubsystem<UBSAudioSubsystem>(this); }
UBSUISubsystem* ABSDemoDirector::UI() const { return BSWorld::GameSubsystem<UBSUISubsystem>(this); }
UBSObjectiveSubsystem* ABSDemoDirector::Story() const { return BSWorld::GameSubsystem<UBSObjectiveSubsystem>(this); }
UBSHorrorDirector* ABSDemoDirector::Horror() const { return BSWorld::WorldSubsystem<UBSHorrorDirector>(this); }
UBSPowerSubsystem* ABSDemoDirector::Power() const { return BSWorld::WorldSubsystem<UBSPowerSubsystem>(this); }

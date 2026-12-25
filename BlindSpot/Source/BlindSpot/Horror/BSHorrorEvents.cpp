#include "Horror/BSHorrorEvents.h"

#include "AI/BSCreatureAIController.h"
#include "AI/BSCreatureCharacter.h"
#include "Audio/BSAmbientEmitter.h"
#include "Audio/BSAudioSubsystem.h"
#include "CollisionQueryParams.h"
#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Environment/BSExposureSubsystem.h"
#include "Environment/BSMirrorActor.h"
#include "Environment/BSPowerSubsystem.h"
#include "Environment/BSPropAnimator.h"
#include "Environment/BSVariantSubsystem.h"
#include "Environment/BSWeatherController.h"
#include "Horror/BSApparition.h"
#include "Horror/BSHorrorDirector.h"
#include "Horror/BSSceneIndex.h"
#include "Interaction/BSDoorActor.h"
#include "Player/BSFlashlightComponent.h"
#include "Player/BSPlayerCharacter.h"

namespace BSHorrorTools
{
	/** Distant enough for lightning to light it, near enough to be felt. */
	constexpr float BoltMeters = 500.f;

	ABSWeatherController* FindWeather(const UWorld* World)
	{
		for (TActorIterator<ABSWeatherController> It(World); It; ++It)
		{
			return *It;
		}
		return nullptr;
	}

	EBSCreatureAnim ParsePose(FName Name)
	{
		if (Name == TEXT("Idle")) return EBSCreatureAnim::Idle;
		if (Name == TEXT("Search")) return EBSCreatureAnim::Search;
		if (Name == TEXT("InspectLocker")) return EBSCreatureAnim::InspectLocker;
		if (Name == TEXT("Walk")) return EBSCreatureAnim::Walk;
		return EBSCreatureAnim::Observe;
	}

	/** Doors that belong to the way in and out are never touched by random events. */
	bool IsStoryDoor(const ABSDoorActor& Door)
	{
		return Door.ActorHasTag(TEXT("Door_SideEntrance")) || Door.ActorHasTag(TEXT("Door_MainEntrance"));
	}

	bool IsUnseen(const UWorld* World, const AActor& Actor)
	{
		FVector Origin;
		FVector Extent;
		Actor.GetActorBounds(false, Origin, Extent);
		const FVector Points[] = { Origin, Origin + FVector(0.0, 0.0, Extent.Z * 0.8), Origin + FVector(Extent.X * 0.8, 0.0, 0.0), Origin - FVector(Extent.X * 0.8, 0.0, 0.0),
			Origin + FVector(0.0, Extent.Y * 0.8, 0.0), Origin - FVector(0.0, Extent.Y * 0.8, 0.0) };
		for (const FVector& Point : Points)
		{
			if (UBSSceneIndex::IsPointVisibleToPlayer(World, Point, &Actor))
			{
				return false;
			}
		}
		return true;
	}

	/** Floor point behind the player for a figure that only cameras or lamps see. */
	bool PlaceBehind(const UWorld* World, const ABSPlayerCharacter& Player, const FVector& View, float Distance, FTransform& OutFloor)
	{
		const FVector Here = Player.GetActorLocation();
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(BSBehindPlayer), false, &Player);
		const FVector Wanted = Here - View * Distance;
		if (World->LineTraceSingleByChannel(Hit, Here, Wanted - View * 35.0, ECC_WorldStatic, Params))
		{
			return false;
		}
		FVector Floor;
		if (!UBSSceneIndex::ProjectToFloor(World, Wanted, Floor))
		{
			return false;
		}
		OutFloor = FTransform(FRotator(0.0, View.Rotation().Yaw, 0.0), Floor);
		return true;
	}
}

// ------------------------------------------------------------------------------------------- Sound

bool UBSHorrorEvent_Sound::FindPlace(FVector& OutLocation) const
{
	const ABSPlayerCharacter* Player = GetPlayer();
	if (!Player)
	{
		return false;
	}
	const FName Where = ReadName(TEXT("Place"), TEXT("Behind"));
	const float Distance = ReadFloat(TEXT("Distance"), 450.f);
	const FVector Here = Player->GetPawnViewLocation();
	const FVector View = GetViewDirection();
	if (Where == TEXT("Target"))
	{
		const TArray<AActor*> Found = FindTargets(ReadName(TEXT("Target")), 120.f, ReadFloat(TEXT("MaxRange"), 2500.f));
		if (Found.IsEmpty())
		{
			return false;
		}
		OutLocation = Found[0]->GetActorLocation();
		return true;
	}
	if (Where == TEXT("Above"))
	{
		const FVector2D Offset = FMath::RandPointInCircle(Distance);
		OutLocation = Here + FVector(Offset.X, Offset.Y, 260.0);
		return true;
	}
	double Yaw = View.Rotation().Yaw;
	if (Where == TEXT("Behind")) Yaw += 180.0 + FMath::FRandRange(-35.0, 35.0);
	else if (Where == TEXT("Side")) Yaw += (FMath::RandBool() ? 90.0 : -90.0) + FMath::FRandRange(-20.0, 20.0);
	else if (Where == TEXT("Ahead")) Yaw += FMath::FRandRange(-25.0, 25.0);
	else if (Where == TEXT("Far")) Yaw += FMath::FRandRange(60.0, 300.0);
	const FVector Direction = FRotator(0.0, Yaw, 0.0).Vector();
	OutLocation = Here + Direction * Distance + FVector(0.0, 0.0, ReadFloat(TEXT("Height"), 0.f));

	// A near voice belongs into this room, not into the wall. Far ones may come from behind walls.
	if (Where != TEXT("Far"))
	{
		FHitResult Hit;
		const FCollisionQueryParams Params(SCENE_QUERY_STAT(BSHorrorSound), false, Player);
		if (GetWorld()->LineTraceSingleByChannel(Hit, Here, OutLocation, ECC_Visibility, Params))
		{
			OutLocation = Hit.ImpactPoint - Direction * 15.0;
		}
	}
	return true;
}

bool UBSHorrorEvent_Sound::CanRun()
{
	FVector Unused;
	return HasCue(ReadName(TEXT("Cue"))) && (ReadName(TEXT("Place")) == TEXT("2D") ? GetPlayer() != nullptr : FindPlace(Unused));
}

void UBSHorrorEvent_Sound::Run()
{
	Left = FMath::Max(1, ReadInt(TEXT("Repeat"), 1));
	if (!FindPlace(Place) && ReadName(TEXT("Place")) != TEXT("2D"))
	{
		Finish();
		return;
	}
	const float Duck = ReadFloat(TEXT("Duck"), 0.f);
	if (Duck > 0.f && GetAudio())
	{
		GetAudio()->DuckAmbience(0.12f, Duck + 1.f);
	}
	After(FMath::Max(0.02f, Duck), [this]() { PlayNext(); });
}

void UBSHorrorEvent_Sound::PlayNext()
{
	UBSAudioSubsystem* Audio = GetAudio();
	const ABSPlayerCharacter* Player = GetPlayer();
	const FName Cue = ReadName(TEXT("Cue"));
	if (!Audio || !Player)
	{
		Finish();
		return;
	}
	if (ReadName(TEXT("Place")) == TEXT("2D"))
	{
		Audio->PlayCue2D(Cue, ReadFloat(TEXT("Volume"), 1.f));
	}
	else
	{
		Sound = Audio->PlayCueAt(Cue, Place, ReadFloat(TEXT("Volume"), 1.f));
	}
	--Left;
	if (Left > 0)
	{
		const float Approach = ReadFloat(TEXT("Approach"), 0.f);
		if (Approach > 0.f)
		{
			const FVector Toward = Player->GetPawnViewLocation() - Place;
			if (Toward.Size() > Approach + 150.0)
			{
				Place += Toward.GetSafeNormal() * Approach;
			}
		}
		After(ReadFloat(TEXT("Interval"), 1.2f) * FMath::FRandRange(0.85f, 1.2f), [this]() { PlayNext(); });
		return;
	}
	const float Length = Audio->GetCueDuration(Cue);
	After(ReadFloat(TEXT("Duration"), Length > 0.f ? Length : 6.f), [this]() { Finish(); });
}

void UBSHorrorEvent_Sound::OnFinish()
{
	// Loops would play for ever; one-shots are over anyway.
	if (GetAudio() && Sound.IsValid())
	{
		GetAudio()->StopComponent(Sound.Get(), 0.6f);
	}
	Sound = nullptr;
}

// ------------------------------------------------------------------------------------------- Steps

bool UBSHorrorEvent_Steps::CanRun()
{
	const ABSPlayerCharacter* Player = GetPlayer();
	if (!Player || Player->IsHidden_BS() || Player->IsSeated())
	{
		return false;
	}
	const double Speed = Player->GetVelocity().Size2D();
	// Following needs somebody who walks, approaching somebody who stands.
	return ReadName(TEXT("Mode"), TEXT("Follow")) == TEXT("Follow") ? Speed > 80.0 && !Player->IsRunning() : Speed < 40.0;
}

void UBSHorrorEvent_Steps::Run()
{
	StartTime = static_cast<float>(GetWorld()->GetTimeSeconds());
	ExtraSteps = FMath::RandRange(2, 4);
	bWalked = false;
	Every(ReadFloat(TEXT("Interval"), 0.62f), [this]() { Step(); });
}

void UBSHorrorEvent_Steps::Step()
{
	const ABSPlayerCharacter* Player = GetPlayer();
	UBSAudioSubsystem* Audio = GetAudio();
	const float Elapsed = static_cast<float>(GetWorld()->GetTimeSeconds()) - StartTime;
	const float Seconds = ReadFloat(TEXT("Seconds"), 14.f);
	if (!Player || !Audio || Elapsed > Seconds + 4.f)
	{
		Finish();
		return;
	}
	const float Far = ReadFloat(TEXT("Distance"), 380.f);
	const float Near = ReadFloat(TEXT("EndDistance"), 160.f);
	const FVector Here = Player->GetActorLocation();
	FVector Back;
	float Distance = Far;
	if (ReadName(TEXT("Mode"), TEXT("Follow")) == TEXT("Follow"))
	{
		const FVector Velocity = Player->GetVelocity();
		if (Velocity.Size2D() > 60.0 && Elapsed <= Seconds)
		{
			bWalked = true;
			Back = -Velocity.GetSafeNormal2D();
		}
		else
		{
			// He has stopped. The other one has not, quite.
			if (!bWalked || ExtraSteps-- <= 0)
			{
				Finish();
				return;
			}
			Back = -GetViewDirection();
			Distance = FMath::Lerp(Near, Far, static_cast<float>(ExtraSteps + 1) / 4.f);
		}
	}
	else
	{
		Back = -GetViewDirection();
		const float Alpha = FMath::Clamp(Elapsed / Seconds, 0.f, 1.f);
		Distance = FMath::Lerp(Far, Near, Alpha);
		if (Alpha >= 1.f)
		{
			Finish();
			return;
		}
	}
	FVector Floor;
	const FVector Place = Here + Back * Distance;
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(BSHorrorSteps), false, Player);
	Params.bReturnPhysicalMaterial = true;
	if (!GetWorld()->LineTraceSingleByChannel(Hit, Place + FVector(0.0, 0.0, 60.0), Place - FVector(0.0, 0.0, 250.0), ECC_Visibility, Params))
	{
		return;
	}
	Floor = Hit.ImpactPoint;
	if (ReadBool(TEXT("Barefoot"), false))
	{
		Audio->PlayCueAt(TEXT("Wit_Step"), Floor, 0.6f);
	}
	else
	{
		Audio->PlayFootstep(UBSAudioSubsystem::SurfaceFromPhysMat(Hit.PhysMaterial.Get()), Floor, false, false);
	}
}

// ------------------------------------------------------------------------------------------- Door

ABSDoorActor* UBSHorrorEvent_Door::FindDoor() const
{
	const ABSPlayerCharacter* Player = GetPlayer();
	if (!Player)
	{
		return nullptr;
	}
	const FName Action = ReadName(TEXT("Action"), TEXT("Close"));
	const float Min = ReadFloat(TEXT("MinDistance"), 250.f);
	const float Max = ReadFloat(TEXT("MaxDistance"), 1800.f);
	const bool bNeedsOpen = Action == TEXT("Close") || Action == TEXT("Slam");
	ABSDoorActor* Best = nullptr;
	double BestDistance = TNumericLimits<double>::Max();
	for (TActorIterator<ABSDoorActor> It(GetWorld()); It; ++It)
	{
		ABSDoorActor* Candidate = *It;
		const double Distance = FVector::Dist(Candidate->GetActorLocation(), Player->GetActorLocation());
		if (Distance < Min || Distance > Max || Distance >= BestDistance || BSHorrorTools::IsStoryDoor(*Candidate) || Candidate->IsHidden())
		{
			continue;
		}
		if (Candidate->IsOpen() != bNeedsOpen || (Action == TEXT("Open") && Candidate->IsLocked()) || Candidate->IsPeeking())
		{
			continue;
		}
		if (ReadBool(TEXT("Unseen"), true) && !BSHorrorTools::IsUnseen(GetWorld(), *Candidate))
		{
			continue;
		}
		Best = Candidate;
		BestDistance = Distance;
	}
	return Best;
}

bool UBSHorrorEvent_Door::CanRun()
{
	return FindDoor() != nullptr;
}

void UBSHorrorEvent_Door::Run()
{
	Door = FindDoor();
	if (!Door.IsValid())
	{
		Finish();
		return;
	}
	const FName Action = ReadName(TEXT("Action"), TEXT("Close"));
	if (Action == TEXT("Close")) Door->Close(false);
	else if (Action == TEXT("Slam")) Door->Close(true);
	else if (Action == TEXT("Open")) Door->Open(false);
	else if (Action == TEXT("Rattle"))
	{
		Door->RattleHandle();
		After(1.6f, [this]() { if (Door.IsValid()) { Door->RattleHandle(); } });
	}
	else if (GetAudio())
	{
		GetAudio()->PlayCueAt(TEXT("Knock"), Door->GetActorLocation() + FVector(0.0, 0.0, 130.0));
	}
	After(4.f, [this]() { Finish(); });
}

// ------------------------------------------------------------------------------------------- Prop

AActor* UBSHorrorEvent_Prop::FindProp() const
{
	for (AActor* Actor : FindTargets(ReadName(TEXT("Target")), ReadFloat(TEXT("MinDistance"), 200.f), ReadFloat(TEXT("MaxDistance"), 1600.f)))
	{
		if (Actor->IsA<ABSPropAnimator>() && !Actor->IsHidden() && (!ReadBool(TEXT("Unseen"), false) || BSHorrorTools::IsUnseen(GetWorld(), *Actor)))
		{
			return Actor;
		}
	}
	return nullptr;
}

bool UBSHorrorEvent_Prop::CanRun()
{
	return FindProp() != nullptr;
}

void UBSHorrorEvent_Prop::Run()
{
	ABSPropAnimator* Prop = Cast<ABSPropAnimator>(FindProp());
	if (!Prop)
	{
		Finish();
		return;
	}
	Prop->Play(ReadName(TEXT("Motion"), TEXT("Nudge")));
	const FName Cue = ReadName(TEXT("Cue"));
	if (GetAudio() && !Cue.IsNone())
	{
		Sound = GetAudio()->PlayCueAttached(Cue, Prop->GetRootComponent());
	}
	After(ReadFloat(TEXT("Seconds"), 4.f), [this]() { Finish(); });
}

void UBSHorrorEvent_Prop::OnFinish()
{
	if (GetAudio() && Sound.IsValid())
	{
		GetAudio()->StopComponent(Sound.Get(), 0.7f);
	}
	Sound = nullptr;
}

// ------------------------------------------------------------------------------------------- Device

bool UBSHorrorEvent_Device::CanRun()
{
	return HasCue(ReadName(TEXT("Cue")))
		&& !FindTargets(ReadName(TEXT("Target")), ReadFloat(TEXT("MinDistance"), 300.f), ReadFloat(TEXT("MaxDistance"), 2200.f)).IsEmpty();
}

void UBSHorrorEvent_Device::Run()
{
	const TArray<AActor*> Found = FindTargets(ReadName(TEXT("Target")), ReadFloat(TEXT("MinDistance"), 300.f), ReadFloat(TEXT("MaxDistance"), 2200.f));
	if (Found.IsEmpty() || !Found[0]->GetRootComponent())
	{
		Finish();
		return;
	}
	Device = Found[0];
	Left = FMath::Max(1, ReadInt(TEXT("Repeat"), 1));

	// One table for all maps.
	const float Lumens = ReadFloat(TEXT("Light"), 0.f) * UBSExposureSubsystem::LitScale(Found[0]);
	if (Lumens > 0.f)
	{
		TArray<FString> Rgb;
		ReadString(TEXT("Color"), TEXT("0.55,0.7,1")).ParseIntoArray(Rgb, TEXT(","));
		const FLinearColor Color = Rgb.Num() == 3 ? FLinearColor(FCString::Atof(*Rgb[0]), FCString::Atof(*Rgb[1]), FCString::Atof(*Rgb[2])) : FLinearColor::White;
		FVector Origin;
		FVector Extent;
		Device->GetActorBounds(false, Origin, Extent);
		Light = NewObject<UPointLightComponent>(Device.Get(), NAME_None, RF_Transient);
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetIntensityUnits(ELightUnits::Lumens);
		Light->SetIntensity(Lumens);
		Light->SetLightColor(Color);
		Light->SetAttenuationRadius(650.f);
		Light->SetSourceRadius(12.f);
		Light->SetupAttachment(Device->GetRootComponent());
		Light->RegisterComponent();
		// In front of the screen, not inside the box.
		Light->SetWorldLocation(Origin + Device->GetActorForwardVector() * (Extent.GetMax() + 8.0));
		if (ReadBool(TEXT("Flicker"), false))
		{
			// Reduced flashes: a slow drift in place of the flicker.
			const bool bSoft = GetDirector() && GetDirector()->ReduceFlashes();
			Every(bSoft ? 0.12f : 0.07f, [this, Lumens, bSoft]()
			{
				if (Light)
				{
					const float Time = static_cast<float>(GetWorld()->GetTimeSeconds());
					Light->SetIntensity(Lumens * (bSoft ? 0.8f + 0.12f * FMath::Sin(Time * 1.7f) : FMath::FRandRange(0.55f, 1.f)));
				}
			});
		}
	}

	PlayAgain();
	const float StopDistance = ReadFloat(TEXT("StopDistance"), 0.f);
	if (StopDistance > 0.f)
	{
		Every(0.2f, [this, StopDistance]()
		{
			const ABSPlayerCharacter* Player = GetPlayer();
			if (!Player || !Device.IsValid() || FVector::Dist(Player->GetActorLocation(), Device->GetActorLocation()) < StopDistance)
			{
				// Silence exactly when he reaches for it.
				Finish();
			}
		});
	}
	After(ReadFloat(TEXT("Seconds"), 12.f), [this]() { Finish(); });
}

void UBSHorrorEvent_Device::PlayAgain()
{
	if (!Device.IsValid() || !GetAudio())
	{
		return;
	}
	Sound = GetAudio()->PlayCueAttached(ReadName(TEXT("Cue")), Device->GetRootComponent());
	if (--Left > 0)
	{
		After(ReadFloat(TEXT("Interval"), 6.f), [this]() { PlayAgain(); });
	}
}

void UBSHorrorEvent_Device::OnFinish()
{
	if (GetAudio() && Sound.IsValid())
	{
		GetAudio()->StopComponent(Sound.Get(), 0.05f);
	}
	Sound = nullptr;
	if (Light)
	{
		Light->DestroyComponent();
		Light = nullptr;
	}
	Device = nullptr;
}

// ------------------------------------------------------------------------------------------- Lights

bool UBSHorrorEvent_Lights::CanRun()
{
	const UBSPowerSubsystem* Power = GetWorld() ? GetWorld()->GetSubsystem<UBSPowerSubsystem>() : nullptr;
	const FName Wanted = GetDirector() ? GetDirector()->GetAreaCircuit() : NAME_None;
	const ABSPlayerCharacter* Player = GetPlayer();
	// Never in a situation that already is dark, and never without a light in the hand.
	return Power && !Wanted.IsNone() && Power->IsCircuitLive(Wanted) && Player && !Player->IsInDarkness()
		&& Player->GetFlashlight() && Player->GetFlashlight()->IsOwned() && Player->GetFlashlight()->GetBattery01() > 0.05f;
}

void UBSHorrorEvent_Lights::Run()
{
	UBSPowerSubsystem* Power = GetWorld()->GetSubsystem<UBSPowerSubsystem>();
	const ABSPlayerCharacter* Player = GetPlayer();
	Circuit = GetDirector()->GetAreaCircuit();
	const bool bSoft = GetDirector()->ReduceFlashes();
	if (ReadName(TEXT("Mode"), TEXT("Sequential")) == TEXT("Dip"))
	{
		// One short dip. With reduced flashes it is longer, so that it reads as a failure and not as a flash.
		Power->BeginBlackout(Circuit, Player->GetActorLocation(), 0.f);
		After(bSoft ? 2.5f : 0.7f, [this]() { Finish(); });
		return;
	}
	// The darkness walks toward the player from where he is looking.
	const FVector Origin = Player->GetActorLocation() + GetViewDirection() * 2500.0;
	const float PerMeter = ReadFloat(TEXT("PerMeter"), 0.12f) * (bSoft ? 1.6f : 1.f);
	Power->BeginBlackout(Circuit, Origin, PerMeter);
	After(PerMeter * 25.f + ReadFloat(TEXT("Seconds"), 7.f), [this]() { Finish(); });
}

void UBSHorrorEvent_Lights::OnFinish()
{
	UBSPowerSubsystem* Power = GetWorld() ? GetWorld()->GetSubsystem<UBSPowerSubsystem>() : nullptr;
	if (Power && !Circuit.IsNone())
	{
		Power->SetCircuitPowered(Circuit, true);
	}
	Circuit = NAME_None;
}

// ------------------------------------------------------------------------------------------- Figure

AActor* UBSHorrorEvent_Figure::FindMarker() const
{
	const float Height = IsElif() ? ABSApparition::FigureHeight : ABSCreatureCharacter::BodyHeight;
	for (AActor* Marker : FindTargets(ReadName(TEXT("Target")), ReadFloat(TEXT("MinDistance"), 900.f), ReadFloat(TEXT("MaxDistance"), 4500.f)))
	{
		if (!UBSSceneIndex::IsFigureVisibleToPlayer(GetWorld(), Marker->GetActorLocation(), Height, nullptr))
		{
			return Marker;
		}
	}
	return nullptr;
}

bool UBSHorrorEvent_Figure::CanRun()
{
	if (IsElif() ? !ABSApparition::IsElifAvailable() : GetFreeCreature() == nullptr)
	{
		return false;
	}
	if (ReadBool(TEXT("Lightning"), false) && !BSHorrorTools::FindWeather(GetWorld()))
	{
		return false;
	}
	return FindMarker() != nullptr;
}

void UBSHorrorEvent_Figure::Run()
{
	const AActor* Marker = FindMarker();
	if (!Marker)
	{
		Finish();
		return;
	}
	Floor = FTransform(FRotator(0.0, Marker->GetActorRotation().Yaw, 0.0), Marker->GetActorLocation());
	Seen = Waited = 0.f;
	bVanishing = false;
	if (IsElif())
	{
		Elif = ABSApparition::SpawnElif(GetWorld(), Floor);
		if (!Elif)
		{
			Finish();
			return;
		}
	}
	else if (ABSCreatureCharacter* Creature = GetFreeCreature())
	{
		Creature->SetPosed(Floor, BSHorrorTools::ParsePose(ReadName(TEXT("Pose"), TEXT("Observe"))), EBSCreaturePresence::Present);
	}
	else
	{
		Finish();
		return;
	}
	Every(0.1f, [this]() { Watch(); });
}

bool UBSHorrorEvent_Figure::IsFigureVisible() const
{
	UBSSceneIndex* Index = GetIndex();
	const AActor* Body = Elif ? static_cast<const AActor*>(Elif) : (Index ? Index->GetCreature(false) : nullptr);
	return UBSSceneIndex::IsFigureVisibleToPlayer(GetWorld(), Floor.GetLocation(), IsElif() ? ABSApparition::FigureHeight : ABSCreatureCharacter::BodyHeight, Body);
}

void UBSHorrorEvent_Figure::Watch()
{
	const bool bVisible = IsFigureVisible();
	Waited += 0.1f;
	if (bVisible)
	{
		if (Seen <= 0.f)
		{
			if (ABSWeatherController* Weather = ReadBool(TEXT("Lightning"), false) ? BSHorrorTools::FindWeather(GetWorld()) : nullptr)
			{
				Weather->TriggerLightning(BSHorrorTools::BoltMeters);
			}
			const FName Cue = ReadName(TEXT("Cue"));
			if (GetAudio() && !Cue.IsNone())
			{
				GetAudio()->PlayCueAt(Cue, Floor.GetLocation() + FVector(0.0, 0.0, 160.0));
			}
			if (!IsElif() && GetDirector())
			{
				GetDirector()->NotifyCreatureEncounter();
			}
		}
		Seen += 0.1f;
	}
	const ABSPlayerCharacter* Player = GetPlayer();
	const bool bTooNear = Player && FVector::Dist(Player->GetActorLocation(), Floor.GetLocation()) < ReadFloat(TEXT("Near"), 450.f);
	const bool bEnough = Seen >= ReadFloat(TEXT("Hold"), 1.6f) || bTooNear || Waited >= ReadFloat(TEXT("Seconds"), 25.f);
	if (!bEnough)
	{
		return;
	}
	if (!bVisible)
	{
		// Looked away: it is not there any more.
		Finish();
	}
	else if (!bVanishing)
	{
		Vanish();
	}
}

void UBSHorrorEvent_Figure::Vanish()
{
	// He keeps staring. Never delete it in front of his eyes: wait a little, then let his light fail for a moment.
	bVanishing = true;
	After(3.f, [this]()
	{
		const ABSPlayerCharacter* Player = GetPlayer();
		UBSFlashlightComponent* Torch = Player ? Player->GetFlashlight() : nullptr;
		UBSPowerSubsystem* Power = GetWorld()->GetSubsystem<UBSPowerSubsystem>();
		const FName Area = GetDirector() ? GetDirector()->GetAreaCircuit() : NAME_None;
		if (Torch && Torch->IsOn())
		{
			Torch->TriggerMalfunction(1.1f);
		}
		const bool bLit = Power && !Area.IsNone() && Power->IsCircuitLive(Area);
		if (bLit)
		{
			// OnFinish switches it on again, however the event ends.
			DarkCircuit = Area;
			Power->BeginBlackout(Area, Floor.GetLocation(), 0.f);
			After(1.2f, [this]() { Finish(); });
		}
		After(0.6f, [this, bLit]()
		{
			if (Elif)
			{
				Elif->SetActorHiddenInGame(true);
			}
			else if (ABSCreatureCharacter* Creature = GetIndex() ? GetIndex()->GetCreature(false) : nullptr)
			{
				Creature->SetPresenceMode(EBSCreaturePresence::Hidden);
			}
			if (!bLit)
			{
				Finish();
			}
		});
	});
}

void UBSHorrorEvent_Figure::OnFinish()
{
	UBSPowerSubsystem* Power = GetWorld() ? GetWorld()->GetSubsystem<UBSPowerSubsystem>() : nullptr;
	if (Power && !DarkCircuit.IsNone())
	{
		Power->SetCircuitPowered(DarkCircuit, true);
	}
	DarkCircuit = NAME_None;
	if (IsElif())
	{
		if (Elif)
		{
			Elif->Destroy();
			Elif = nullptr;
		}
		return;
	}
	ABSCreatureCharacter* Creature = GetIndex() ? GetIndex()->GetCreature(false) : nullptr;
	if (Creature && Creature->IsPosed())
	{
		Creature->ClearPose();
	}
}

// ------------------------------------------------------------------------------------------- Mirror

ABSMirrorActor* UBSHorrorEvent_Mirror::FindMirror() const
{
	for (AActor* Actor : FindTargets(TEXT("HT_Mirror"), 40.f, 420.f))
	{
		ABSMirrorActor* Candidate = Cast<ABSMirrorActor>(Actor);
		if (Candidate && !Candidate->IsHidden() && UBSSceneIndex::GetViewAngle(GetWorld(), Candidate->GetActorLocation()) < 35.f)
		{
			return Candidate;
		}
	}
	return nullptr;
}

bool UBSHorrorEvent_Mirror::CanRun()
{
	if (!FindMirror())
	{
		return false;
	}
	FTransform Unused;
	return ReadName(TEXT("Mode"), TEXT("Delay")) != TEXT("Figure")
		|| (GetFreeCreature() && BSHorrorTools::PlaceBehind(GetWorld(), *GetPlayer(), GetViewDirection(), 170.f, Unused));
}

void UBSHorrorEvent_Mirror::Run()
{
	Mirror = FindMirror();
	bChangedDelay = bShowsFigure = false;
	if (!Mirror.IsValid())
	{
		Finish();
		return;
	}
	if (ReadName(TEXT("Mode"), TEXT("Delay")) == TEXT("Figure"))
	{
		// The mirror itself removes the figure when he turns from the glass.
		const float Seconds = ReadFloat(TEXT("Seconds"), 4.f);
		bShowsFigure = Mirror->ShowFigureBehindPlayer(Seconds, 170.f);
		if (!bShowsFigure)
		{
			Finish();
			return;
		}
		if (GetAudio())
		{
			GetAudio()->DuckAmbience(0.2f, 3.f);
		}
		After(Seconds + 0.2f, [this]() { Finish(); });
		return;
	}
	OldDelay = Mirror->DelaySeconds;
	Mirror->SetDelay(ReadFloat(TEXT("Delay"), 0.4f));
	bChangedDelay = true;
	After(ReadFloat(TEXT("Seconds"), 8.f), [this]() { Finish(); });
}

void UBSHorrorEvent_Mirror::OnFinish()
{
	if (Mirror.IsValid())
	{
		if (bChangedDelay) { Mirror->SetDelay(OldDelay); }
		if (bShowsFigure) { Mirror->HideFigure(); }
	}
	bChangedDelay = bShowsFigure = false;
	Mirror = nullptr;
}

// ------------------------------------------------------------------------------------------- Camera

bool UBSHorrorEvent_Camera::CanRun()
{
	const TArray<AActor*> Monitors = FindTargets(ReadName(TEXT("Target"), TEXT("Monitor_Main")), 30.f, 260.f);
	FTransform Behind;
	return !Monitors.IsEmpty() && GetFreeCreature() && UBSSceneIndex::GetViewAngle(GetWorld(), Monitors[0]->GetActorLocation()) < 40.f
		&& BSHorrorTools::PlaceBehind(GetWorld(), *GetPlayer(), GetViewDirection(), 125.f, Behind);
}

void UBSHorrorEvent_Camera::Run()
{
	FTransform Behind;
	ABSCreatureCharacter* Creature = GetFreeCreature();
	if (!Creature || !BSHorrorTools::PlaceBehind(GetWorld(), *GetPlayer(), GetViewDirection(), 125.f, Behind))
	{
		Finish();
		return;
	}
	Creature->SetPosed(Behind, EBSCreatureAnim::Observe, EBSCreaturePresence::CaptureOnly);
	if (GetAudio())
	{
		GetAudio()->DuckAmbience(0.25f, 3.f);
	}
	After(ReadFloat(TEXT("Seconds"), 5.f), [this]() { Finish(); });
}

void UBSHorrorEvent_Camera::OnFinish()
{
	ABSCreatureCharacter* Creature = GetIndex() ? GetIndex()->GetCreature(false) : nullptr;
	if (Creature && Creature->IsPosed())
	{
		Creature->ClearPose();
	}
}

// ------------------------------------------------------------------------------------------- Swap

void UBSHorrorEvent_Swap::CollectPairs()
{
	Pairs.Reset();
	UBSSceneIndex* Index = GetIndex();
	const FString OldTag = ReadString(TEXT("Old"));
	const FString NewTag = ReadString(TEXT("New"));
	if (!Index || OldTag.IsEmpty() || NewTag.IsEmpty())
	{
		return;
	}
	for (AActor* Actor : Index->FindAll(FName(*OldTag)))
	{
		for (const FName Tag : Actor->Tags)
		{
			const FString Text = Tag.ToString();
			if (!Text.StartsWith(OldTag))
			{
				continue;
			}
			for (AActor* Other : Index->FindAll(FName(*NewTag)))
			{
				if (Other->ActorHasTag(FName(*(NewTag + Text.RightChop(OldTag.Len())))))
				{
					Pairs.Add({ Actor, Other });
				}
			}
			break;
		}
	}
	// The order must be the same after every load.
	Pairs.Sort([](const FPair& A, const FPair& B)
	{
		return A.Old->GetActorLocation().X + A.Old->GetActorLocation().Y * 0.001 < B.Old->GetActorLocation().X + B.Old->GetActorLocation().Y * 0.001;
	});
}

void UBSHorrorEvent_Swap::SetSwapped(const FPair& Pair, bool bSwapped)
{
	if (Pair.Old.IsValid() && Pair.New.IsValid())
	{
		Pair.Old->SetActorHiddenInGame(bSwapped);
		Pair.New->SetActorHiddenInGame(!bSwapped);
	}
}

void UBSHorrorEvent_Swap::Prepare(int32 TimesFired)
{
	CollectPairs();
	for (int32 Slot = 0; Slot < Pairs.Num(); ++Slot)
	{
		SetSwapped(Pairs[Slot], Slot < TimesFired);
	}
}

int32 UBSHorrorEvent_Swap::FindUnseenPair() const
{
	const ABSPlayerCharacter* Player = GetPlayer();
	const float Max = ReadFloat(TEXT("MaxDistance"), 3000.f);
	for (int32 Slot = 0; Slot < Pairs.Num(); ++Slot)
	{
		const FPair& Pair = Pairs[Slot];
		if (Player && Pair.Old.IsValid() && Pair.New.IsValid() && !Pair.Old->IsHidden()
			&& FVector::Dist(Pair.Old->GetActorLocation(), Player->GetActorLocation()) < Max
			&& BSHorrorTools::IsUnseen(GetWorld(), *Pair.Old) && BSHorrorTools::IsUnseen(GetWorld(), *Pair.New))
		{
			return Slot;
		}
	}
	return INDEX_NONE;
}

bool UBSHorrorEvent_Swap::CanRun()
{
	return FindUnseenPair() != INDEX_NONE;
}

void UBSHorrorEvent_Swap::Run()
{
	const int32 Slot = FindUnseenPair();
	if (Slot != INDEX_NONE)
	{
		SetSwapped(Pairs[Slot], true);
		const FName Cue = ReadName(TEXT("Cue"));
		if (GetAudio() && !Cue.IsNone())
		{
			GetAudio()->PlayCueAt(Cue, Pairs[Slot].New->GetActorLocation(), 0.7f);
		}
	}
	After(1.f, [this]() { Finish(); });
}

// ------------------------------------------------------------------------------------------- Flashlight

bool UBSHorrorEvent_Flashlight::CanRun()
{
	const ABSPlayerCharacter* Player = GetPlayer();
	return Player && !Player->IsHidden_BS() && Player->GetFlashlight() && Player->GetFlashlight()->IsOn();
}

void UBSHorrorEvent_Flashlight::Run()
{
	const float Seconds = ReadFloat(TEXT("Seconds"), 3.5f);
	GetPlayer()->GetFlashlight()->TriggerMalfunction(Seconds);
	After(Seconds, [this]() { Finish(); });
}

// ------------------------------------------------------------------------------------------- Announcement

bool UBSHorrorEvent_Announcement::CanRun()
{
	return HasCue(ReadName(TEXT("Cue"))) && !FindTargets(ReadName(TEXT("Target"), TEXT("Speaker")), 0.f, 3500.f).IsEmpty();
}

void UBSHorrorEvent_Announcement::Run()
{
	const TArray<AActor*> Speakers = FindTargets(ReadName(TEXT("Target"), TEXT("Speaker")), 0.f, 3500.f);
	UBSAudioSubsystem* Audio = GetAudio();
	if (Speakers.IsEmpty() || !Audio)
	{
		Finish();
		return;
	}
	const TWeakObjectPtr<AActor> Speaker = Speakers[0];
	if (ReadBool(TEXT("Static"), true))
	{
		Hiss = Audio->PlayCueAttached(TEXT("Radio_Static"), Speaker->GetRootComponent());
	}
	const FName Cue = ReadName(TEXT("Cue"));
	After(1.4f, [this, Speaker, Cue]()
	{
		if (Speaker.IsValid() && GetAudio())
		{
			GetAudio()->PlayCueAt(Cue, Speaker->GetActorLocation());
		}
	});
	After(1.4f + FMath::Max(2.f, Audio->GetCueDuration(Cue)) + 0.6f, [this]() { Finish(); });
}

void UBSHorrorEvent_Announcement::OnFinish()
{
	if (GetAudio() && Hiss.IsValid())
	{
		GetAudio()->StopComponent(Hiss.Get(), 0.15f);
	}
	Hiss = nullptr;
}

// ------------------------------------------------------------------------------------------- Shadow

AActor* UBSHorrorEvent_Shadow::FindMarker() const
{
	const TArray<AActor*> Found = FindTargets(ReadName(TEXT("Target"), TEXT("HT_ArmShadow")), 150.f, 1500.f);
	return Found.IsEmpty() ? nullptr : Found[0];
}

bool UBSHorrorEvent_Shadow::CanRun()
{
	const ABSCreatureCharacter* Creature = GetFreeCreature();
	const ABSPlayerCharacter* Player = GetPlayer();
	// Without the real body the placeholder would throw the shadow of a cylinder.
	if (!Creature || !Creature->HasBody() || !Player)
	{
		return false;
	}
	if (ReadName(TEXT("Mode"), TEXT("Follow")) == TEXT("Cast"))
	{
		return FindMarker() != nullptr;
	}
	// A shadow needs a lamp, and the player's own must be moving to be compared with.
	return !Player->IsInDarkness() && Player->GetVelocity().Size2D() > 60.0;
}

void UBSHorrorEvent_Shadow::Run()
{
	ABSCreatureCharacter* Creature = GetFreeCreature();
	const ABSPlayerCharacter* Player = GetPlayer();
	bPosed = false;
	Trail.Reset();
	if (!Creature || !Player)
	{
		Finish();
		return;
	}
	bPosed = true;
	if (ReadName(TEXT("Mode"), TEXT("Follow")) == TEXT("Cast"))
	{
		const AActor* Marker = FindMarker();
		if (!Marker)
		{
			Finish();
			return;
		}
		Creature->SetPosed(FTransform(FRotator(0.0, Marker->GetActorRotation().Yaw, 0.0), Marker->GetActorLocation()),
			BSHorrorTools::ParsePose(ReadName(TEXT("Pose"), TEXT("InspectLocker"))), EBSCreaturePresence::ShadowOnly);
	}
	else
	{
		const FVector Feet = Player->GetActorLocation() - FVector(0.0, 0.0, Player->GetSimpleCollisionHalfHeight());
		Creature->SetPosed(FTransform(Player->GetActorRotation(), Feet), EBSCreatureAnim::Walk, EBSCreaturePresence::ShadowOnly);
		Every(0.02f, [this]() { Follow(); });
	}
	After(ReadFloat(TEXT("Seconds"), 8.f), [this]() { Finish(); });
}

void UBSHorrorEvent_Shadow::Follow()
{
	const ABSPlayerCharacter* Player = GetPlayer();
	ABSCreatureCharacter* Creature = GetIndex() ? GetIndex()->GetCreature(false) : nullptr;
	if (!Player || !Creature || !Creature->IsPosed())
	{
		Finish();
		return;
	}
	const double Time = GetWorld()->GetTimeSeconds();
	FSample Sample;
	Sample.Time = Time;
	Sample.Floor = FTransform(FRotator(0.0, Player->GetActorRotation().Yaw, 0.0), Player->GetActorLocation() - FVector(0.0, 0.0, Player->GetSimpleCollisionHalfHeight()));
	Trail.Add(Sample);
	const double Wanted = Time - ReadFloat(TEXT("Delay"), 0.7f);
	int32 Slot = 0;
	while (Slot + 1 < Trail.Num() && Trail[Slot + 1].Time <= Wanted)
	{
		++Slot;
	}
	if (Slot > 0)
	{
		Trail.RemoveAt(0, Slot);
	}
	Creature->MovePosed(Trail[0].Floor);
}

void UBSHorrorEvent_Shadow::OnFinish()
{
	ABSCreatureCharacter* Creature = GetIndex() ? GetIndex()->GetCreature(false) : nullptr;
	if (bPosed && Creature && Creature->IsPosed())
	{
		Creature->ClearPose();
	}
	bPosed = false;
	Trail.Reset();
}

// ------------------------------------------------------------------------------------------- Variant

bool UBSHorrorEvent_Variant::CanRun()
{
	UBSSceneIndex* Index = GetIndex();
	const UBSVariantSubsystem* Variants = GetWorld() ? GetWorld()->GetSubsystem<UBSVariantSubsystem>() : nullptr;
	const FName On = ReadName(TEXT("On"));
	const FName Off = ReadName(TEXT("Off"));
	return Index && Variants && Index->HasVariant(On) && Variants->IsVariantSafeToSwap(On) && (Off.IsNone() || Variants->IsVariantSafeToSwap(Off));
}

void UBSHorrorEvent_Variant::Run()
{
	UBSVariantSubsystem* Variants = GetWorld()->GetSubsystem<UBSVariantSubsystem>();
	const FName Off = ReadName(TEXT("Off"));
	if (!Off.IsNone())
	{
		Variants->SetVariantActive(Off, false);
	}
	Variants->SetVariantActive(ReadName(TEXT("On")), true);
	const FName Cue = ReadName(TEXT("Cue"));
	if (GetAudio() && !Cue.IsNone())
	{
		GetAudio()->PlayCue2D(Cue, 0.5f);
	}
	After(1.f, [this]() { Finish(); });
}

// ------------------------------------------------------------------------------------------- Clock

bool UBSHorrorEvent_Clock::CanRun()
{
	return HasCue(TEXT("Clock_Tick")) && !FindTargets(ReadName(TEXT("Target"), TEXT("HT_Clock")), 0.f, ReadFloat(TEXT("MaxDistance"), 1800.f)).IsEmpty();
}

void UBSHorrorEvent_Clock::Run()
{
	const TArray<AActor*> Clocks = FindTargets(ReadName(TEXT("Target"), TEXT("HT_Clock")), 0.f, ReadFloat(TEXT("MaxDistance"), 1800.f));
	if (Clocks.IsEmpty() || !GetAudio())
	{
		Finish();
		return;
	}
	Stopped.Reset();
	GetAudio()->DuckAmbience(0.3f, 4.f);
	Tick = GetAudio()->PlayCueAttached(TEXT("Clock_Tick"), Clocks[0]->GetRootComponent());
	const float Seconds = ReadFloat(TEXT("Seconds"), 9.f);
	After(4.f, [this, Seconds]()
	{
		for (TActorIterator<ABSAmbientEmitter> It(GetWorld()); It; ++It)
		{
			if (It->CueId == TEXT("Clock_Tick") && It->IsPlaying())
			{
				It->SetPlaying(false, 0.01f);
				Stopped.Add(*It);
			}
		}
		if (GetAudio())
		{
			GetAudio()->StopComponent(Tick.Get(), 0.f);
			GetAudio()->DuckAmbience(0.05f, Seconds);
		}
	});
	After(4.f + Seconds, [this]() { Finish(); });
}

void UBSHorrorEvent_Clock::OnFinish()
{
	if (GetAudio() && Tick.IsValid())
	{
		GetAudio()->StopComponent(Tick.Get(), 0.2f);
	}
	for (const TWeakObjectPtr<ABSAmbientEmitter>& Emitter : Stopped)
	{
		if (Emitter.IsValid())
		{
			Emitter->SetPlaying(true);
		}
	}
	Stopped.Reset();
	Tick = nullptr;
}

// ------------------------------------------------------------------------------------------- Creature

bool UBSHorrorEvent_Creature::CanRun()
{
	const ABSCreatureCharacter* Creature = GetFreeCreature();
	const ABSPlayerCharacter* Player = GetPlayer();
	FVector Unused;
	return Creature && Creature->GetCreatureController() && Player && !Player->IsHidden_BS()
		&& Creature->GetCreatureController()->FindUnseenPoint(Player->GetActorLocation(), 1200.f, 3000.f, Unused);
}

void UBSHorrorEvent_Creature::Run()
{
	ABSCreatureCharacter* Creature = GetFreeCreature();
	ABSCreatureAIController* Brain = Creature ? Creature->GetCreatureController() : nullptr;
	const FName Wanted = ReadName(TEXT("State"), TEXT("Patrol"));
	const EBSCreatureState State = Wanted == TEXT("Stalk") ? EBSCreatureState::Stalk : (Wanted == TEXT("Observe") ? EBSCreatureState::Observe : EBSCreatureState::Patrol);
	if (!Brain)
	{
		Finish();
		return;
	}
	Brain->SetAggression(ReadFloat(TEXT("Aggression"), 0.2f));
	if (!Brain->EmergeSomewhereUnseen(State))
	{
		Finish();
		return;
	}
	const float Limit = ReadFloat(TEXT("Seconds"), 40.f);
	Every(0.5f, [this, Limit, Start = static_cast<float>(GetWorld()->GetTimeSeconds())]()
	{
		const ABSCreatureCharacter* Body = GetIndex() ? GetIndex()->GetCreature(false) : nullptr;
		const ABSCreatureAIController* Controller = Body ? Body->GetCreatureController() : nullptr;
		const bool bGone = !Body || !Body->IsPresent();
		const bool bOver = static_cast<float>(GetWorld()->GetTimeSeconds()) - Start > Limit && Controller && !Controller->IsHunting();
		if (bGone || bOver)
		{
			Finish();
		}
	});
}

void UBSHorrorEvent_Creature::OnFinish()
{
	const ABSCreatureCharacter* Creature = GetIndex() ? GetIndex()->GetCreature(false) : nullptr;
	ABSCreatureAIController* Brain = Creature ? Creature->GetCreatureController() : nullptr;
	if (Brain && Creature->IsPresent())
	{
		// Leaves on foot when the player is watching.
		Brain->ForceDisappear();
	}
}

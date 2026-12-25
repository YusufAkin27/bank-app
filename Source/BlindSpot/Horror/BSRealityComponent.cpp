#include "Horror/BSRealityComponent.h"

#include "AI/BSCreatureCharacter.h"
#include "Audio/BSAudioSubsystem.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Horror/BSHorrorDirector.h"
#include "Horror/BSSceneIndex.h"
#include "Player/BSPlayerCharacter.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogBSReality, Log, All);

namespace
{
	constexpr float GInterval = 0.25f;

	struct FBSFalseSound
	{
		const TCHAR* Cue;
		float Distance;
		float Volume;
		/** Highest stability at which it may be heard. */
		float MaxStability;
	};

	const FBSFalseSound GFalseSounds[] =
	{
		{ TEXT("Tap_Wall"), 700.f, 0.6f, 75.f },
		{ TEXT("Amb_DistantDoor"), 1500.f, 1.f, 75.f },
		{ TEXT("Amb_WoodCreak"), 450.f, 0.8f, 75.f },
		{ TEXT("Step_Tile"), 600.f, 0.6f, 60.f },
		{ TEXT("Handle_Rattle"), 900.f, 0.5f, 50.f },
		{ TEXT("Wit_Joint"), 500.f, 0.6f, 45.f },
		{ TEXT("Wit_Whisper"), 350.f, 0.5f, 35.f },
		{ TEXT("Child_Laugh"), 1600.f, 0.5f, 30.f }
	};
}

UBSRealityComponent::UBSRealityComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UBSRealityComponent::BeginPlay()
{
	Super::BeginPlay();
	GetWorld()->GetTimerManager().SetTimer(Timer, this, &UBSRealityComponent::Update, GInterval, true);
}

void UBSRealityComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(Timer);
	}
	Super::EndPlay(Reason);
}

void UBSRealityComponent::ApplyLoss(float Amount, FName Reason)
{
	Model.Loss(Amount);
	UE_LOG(LogBSReality, Verbose, TEXT("Stability -%.1f (%s) = %.1f"), Amount, *Reason.ToString(), Model.Get());
	Publish(false);
}

void UBSRealityComponent::Recover(float Amount, FName Reason)
{
	Model.Recover(Amount);
	UE_LOG(LogBSReality, Verbose, TEXT("Stability +%.1f (%s) = %.1f"), Amount, *Reason.ToString(), Model.Get());
	Publish(false);
}

void UBSRealityComponent::SetStability(float Value)
{
	Model.Set(Value);
	Publish(true);
}

void UBSRealityComponent::Publish(bool bForce)
{
	if (bForce || FMath::Abs(Model.Get() - LastPublished) >= 0.5f)
	{
		LastPublished = Model.Get();
		OnStabilityChanged.Broadcast(LastPublished);
	}
}

void UBSRealityComponent::Update()
{
	const ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(GetOwner());
	UBSHorrorDirector* Director = GetWorld()->GetSubsystem<UBSHorrorDirector>();
	if (!Player || Player->GetHealth() <= 0.f)
	{
		return;
	}
	UBSSceneIndex* Index = UBSSceneIndex::Get(this);
	const ABSCreatureCharacter* Creature = Index ? Index->GetCreature(false) : nullptr;

	BSLogic::RealityInputs In;
	In.bInDarkness = Player->IsInDarkness();
	In.bCreatureVisible = Creature && Creature->IsVisibleToPlayer();
	In.bSafeZone = Director && Director->IsInSafeZone();
	In.bBeingChased = Director && Director->IsBeingChased();
	In.Tension = Director ? Director->GetTension() : 0.f;
	Model.Update(GInterval, In);
	Publish(false);

	const UGameInstance* GameInstance = GetWorld()->GetGameInstance();
	if (UBSAudioSubsystem* Audio = GameInstance ? GameInstance->GetSubsystem<UBSAudioSubsystem>() : nullptr)
	{
		Audio->SetDistortion(Model.Distortion());
	}

	// False sounds: only while nothing real is going on, so that they never hide a real threat.
	const float Interval = Model.FalseSoundInterval();
	const bool bQuiet = Director && !Director->IsBlocked() && !In.bBeingChased && !(Creature && Creature->IsPresent());
	if (Interval > 0.f && bQuiet)
	{
		UntilFalseSound = FMath::Min(UntilFalseSound, Interval * 1.4f) - GInterval;
		if (UntilFalseSound <= 0.f)
		{
			UntilFalseSound = Interval * FMath::FRandRange(0.7f, 1.4f);
			PlayFalseSound();
		}
	}

	// Rooms that are not what they were. The events check themselves that the player neither sees nor stands in the place.
	UntilVariant = FMath::Max(0.f, UntilVariant - GInterval);
	if (Model.AllowsVariantSwap() && bQuiet && UntilVariant <= 0.f)
	{
		UntilVariant = 120.f;
		static const FName Swaps[] = { TEXT("HE_RepeatedRoom"), TEXT("HE_WritingChanges"), TEXT("HE_PhotoChanges"), TEXT("HE_AreaChanged") };
		const int32 First = FMath::RandRange(0, UE_ARRAY_COUNT(Swaps) - 1);
		for (int32 Try = 0; Try < static_cast<int32>(UE_ARRAY_COUNT(Swaps)); ++Try)
		{
			if (Director->TryTriggerEvent(Swaps[(First + Try) % UE_ARRAY_COUNT(Swaps)], false))
			{
				break;
			}
		}
	}
}

void UBSRealityComponent::PlayFalseSound()
{
	TArray<const FBSFalseSound*> Allowed;
	for (const FBSFalseSound& Entry : GFalseSounds)
	{
		if (Model.Get() <= Entry.MaxStability && LastFalseSound != FName(Entry.Cue))
		{
			Allowed.Add(&Entry);
		}
	}
	const UGameInstance* GameInstance = GetWorld()->GetGameInstance();
	UBSAudioSubsystem* Audio = GameInstance ? GameInstance->GetSubsystem<UBSAudioSubsystem>() : nullptr;
	if (Allowed.IsEmpty() || !Audio)
	{
		return;
	}
	const FBSFalseSound& Pick = *Allowed[FMath::RandRange(0, Allowed.Num() - 1)];
	LastFalseSound = Pick.Cue;
	// Behind or to the side, where a look finds nothing.
	const double Yaw = GetOwner()->GetActorRotation().Yaw + 180.0 + FMath::FRandRange(-80.0, 80.0);
	const FVector Place = GetOwner()->GetActorLocation() + FRotator(0.0, Yaw, 0.0).Vector() * Pick.Distance;
	Audio->PlayCueAt(Pick.Cue, Place, Pick.Volume);
}

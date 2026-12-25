#include "Horror/BSHorrorEvent.h"

#include "AI/BSCreatureCharacter.h"
#include "Audio/BSAudioSubsystem.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Horror/BSHorrorDirector.h"
#include "Horror/BSSceneIndex.h"
#include "Player/BSPlayerCharacter.h"
#include "TimerManager.h"

UWorld* UBSHorrorEvent::GetWorld() const
{
	// The class default object has no world.
	return HasAnyFlags(RF_ClassDefaultObject) || !GetOuter() ? nullptr : GetOuter()->GetWorld();
}

void UBSHorrorEvent::Setup(FName InEventId, const FBSHorrorEventRow& InRow)
{
	EventId = InEventId;
	Row = InRow;
	Values.Reset();
	TArray<FString> Pairs;
	Row.Params.ParseIntoArray(Pairs, TEXT(";"));
	for (const FString& Pair : Pairs)
	{
		FString Key;
		FString Value;
		if (Pair.Split(TEXT("="), &Key, &Value))
		{
			Values.Add(Key.TrimStartAndEnd(), Value.TrimStartAndEnd());
		}
	}
}

FName UBSHorrorEvent::GetFamily() const
{
	return ReadName(TEXT("Family"), GetClass()->GetFName());
}

void UBSHorrorEvent::Start()
{
	if (!bRunning)
	{
		bRunning = true;
		Run();
	}
}

void UBSHorrorEvent::Finish()
{
	if (!bRunning)
	{
		return;
	}
	bRunning = false;
	if (UWorld* World = GetWorld())
	{
		for (FTimerHandle& Timer : Timers)
		{
			World->GetTimerManager().ClearTimer(Timer);
		}
	}
	Timers.Reset();
	OnFinish();
	if (UBSHorrorDirector* Director = GetDirector())
	{
		Director->HandleEventFinished(this);
	}
}

FString UBSHorrorEvent::ReadString(const TCHAR* Key, const TCHAR* Default) const
{
	const FString* Value = Values.Find(Key);
	return Value ? *Value : FString(Default);
}

FName UBSHorrorEvent::ReadName(const TCHAR* Key, FName Default) const
{
	const FString* Value = Values.Find(Key);
	return Value && !Value->IsEmpty() ? FName(**Value) : Default;
}

float UBSHorrorEvent::ReadFloat(const TCHAR* Key, float Default) const
{
	const FString* Value = Values.Find(Key);
	return Value ? FCString::Atof(**Value) : Default;
}

int32 UBSHorrorEvent::ReadInt(const TCHAR* Key, int32 Default) const
{
	const FString* Value = Values.Find(Key);
	return Value ? FCString::Atoi(**Value) : Default;
}

bool UBSHorrorEvent::ReadBool(const TCHAR* Key, bool bDefault) const
{
	return ReadInt(Key, bDefault ? 1 : 0) != 0;
}

// The action runs from a copy: it may call Finish(), which clears the timer that owns it.
void UBSHorrorEvent::After(float Seconds, TFunction<void()> Action)
{
	UWorld* World = GetWorld();
	if (!World || !bRunning)
	{
		return;
	}
	FTimerHandle& Handle = Timers.AddDefaulted_GetRef();
	World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(this, [Action = MoveTemp(Action)]() { const TFunction<void()> Copy = Action; Copy(); }), FMath::Max(0.01f, Seconds), false);
}

void UBSHorrorEvent::Every(float Interval, TFunction<void()> Action)
{
	UWorld* World = GetWorld();
	if (!World || !bRunning)
	{
		return;
	}
	FTimerHandle& Handle = Timers.AddDefaulted_GetRef();
	World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(this, [Action = MoveTemp(Action)]() { const TFunction<void()> Copy = Action; Copy(); }), FMath::Max(0.01f, Interval), true);
}

UBSHorrorDirector* UBSHorrorEvent::GetDirector() const
{
	return Cast<UBSHorrorDirector>(GetOuter());
}

UBSAudioSubsystem* UBSHorrorEvent::GetAudio() const
{
	const UWorld* World = GetWorld();
	const UGameInstance* GameInstance = World ? World->GetGameInstance() : nullptr;
	return GameInstance ? GameInstance->GetSubsystem<UBSAudioSubsystem>() : nullptr;
}

UBSSceneIndex* UBSHorrorEvent::GetIndex() const
{
	return GetWorld() ? GetWorld()->GetSubsystem<UBSSceneIndex>() : nullptr;
}

ABSPlayerCharacter* UBSHorrorEvent::GetPlayer() const
{
	return UBSSceneIndex::GetPlayer(GetWorld());
}

ABSCreatureCharacter* UBSHorrorEvent::GetFreeCreature() const
{
	UBSSceneIndex* Index = GetIndex();
	ABSCreatureCharacter* Creature = Index ? Index->GetCreature(false) : nullptr;
	return Creature && !Creature->IsPosed() && Creature->GetPresenceMode() == EBSCreaturePresence::Hidden ? Creature : nullptr;
}

bool UBSHorrorEvent::HasCue(FName Cue) const
{
	const UBSAudioSubsystem* Audio = GetAudio();
	return Audio && Audio->HasCue(Cue);
}

FVector UBSHorrorEvent::GetViewDirection() const
{
	FVector Eye;
	FRotator Rotation;
	return UBSSceneIndex::GetPlayerView(GetWorld(), Eye, Rotation) ? FRotator(0.0, Rotation.Yaw, 0.0).Vector() : FVector::ForwardVector;
}

TArray<AActor*> UBSHorrorEvent::FindTargets(FName Tag, float MinDistance, float MaxDistance) const
{
	UBSSceneIndex* Index = GetIndex();
	const ABSPlayerCharacter* Player = GetPlayer();
	if (!Index || !Player || Tag.IsNone())
	{
		return {};
	}
	const FVector Here = Player->GetActorLocation();
	TArray<AActor*> Result = Index->FindAll(Tag);
	Result.RemoveAll([&Here, MinDistance, MaxDistance](const AActor* Actor)
	{
		const double Distance = FVector::Dist(Actor->GetActorLocation(), Here);
		return Distance < MinDistance || Distance > MaxDistance;
	});
	Result.Sort([&Here](const AActor& A, const AActor& B)
	{
		return FVector::DistSquared(A.GetActorLocation(), Here) < FVector::DistSquared(B.GetActorLocation(), Here);
	});
	return Result;
}

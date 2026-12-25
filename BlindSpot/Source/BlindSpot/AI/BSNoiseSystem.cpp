#include "AI/BSNoiseSystem.h"

#include "CollisionQueryParams.h"
#include "Core/Logic/NoiseModel.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"

namespace
{
	constexpr int32 GMaxRecentNoises = 16;
	constexpr int32 GMaxWalls = 4;
}

bool UBSNoiseSystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UBSNoiseSystem::ReportNoise(const FBSNoiseEvent& Noise)
{
	if (Noise.Loudness <= 0.f || !GetWorld())
	{
		return;
	}
	FBSNoiseEvent Event = Noise;
	Event.Loudness = FMath::Clamp(Event.Loudness, 0.f, 1.f);
	if (Event.Radius <= 0.f)
	{
		Event.Radius = BSLogic::NoiseModel::Radius(static_cast<BSLogic::ENoiseKind>(Event.Type), Event.Loudness);
	}
	if (Event.WorldTime <= 0.f)
	{
		Event.WorldTime = static_cast<float>(GetWorld()->GetTimeSeconds());
	}
	Recent.Insert(Event, 0);
	if (Recent.Num() > GMaxRecentNoises)
	{
		Recent.SetNum(GMaxRecentNoises);
	}
	OnNoise.Broadcast(Event);
}

void UBSNoiseSystem::MakeNoise(const UObject* WorldContext, FVector Location, float Loudness, EBSNoiseType Type, AActor* Source)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	UBSNoiseSystem* System = World ? World->GetSubsystem<UBSNoiseSystem>() : nullptr;
	if (!System)
	{
		return;
	}
	FBSNoiseEvent Event;
	Event.Location = Location;
	Event.Loudness = Loudness;
	Event.Type = Type;
	Event.Source = Source;
	System->ReportNoise(Event);
}

float UBSNoiseSystem::GetPerceivedLoudness(const FBSNoiseEvent& Noise, const FVector& Listener, const AActor* IgnoredListener) const
{
	const UWorld* World = GetWorld();
	const float Distance = static_cast<float>(FVector::Dist(Noise.Location, Listener));
	if (!World || Distance >= Noise.Radius)
	{
		return 0.f;
	}

	// Count the solid blockers between source and listener. Static geometry only: people do not stop sound.
	FCollisionQueryParams Params(SCENE_QUERY_STAT(BSNoiseWalls), false);
	Params.AddIgnoredActor(IgnoredListener);
	Params.AddIgnoredActor(Noise.Source.Get());
	int32 Walls = 0;
	FVector Start = Noise.Location + FVector(0.0, 0.0, 30.0);
	const FVector Direction = (Listener - Start).GetSafeNormal();
	while (Walls < GMaxWalls && FVector::DotProduct(Listener - Start, Direction) > 10.0)
	{
		FHitResult Hit;
		if (!World->LineTraceSingleByChannel(Hit, Start, Listener, ECC_Visibility, Params))
		{
			break;
		}
		if (!Cast<APawn>(Hit.GetActor()))
		{
			++Walls;
		}
		// 30 cm further on, i.e. behind a normal wall.
		Start = Hit.ImpactPoint + Direction * 30.0;
	}
	return BSLogic::NoiseModel::Perceived(Noise.Loudness, Noise.Radius, Distance, Walls, Masking);
}

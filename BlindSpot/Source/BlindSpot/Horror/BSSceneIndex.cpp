#include "Horror/BSSceneIndex.h"

#include "AI/BSCreatureCharacter.h"
#include "Audio/BSAudioSubsystem.h"
#include "Camera/PlayerCameraManager.h"
#include "CollisionQueryParams.h"
#include "Core/BSProjectSettings.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Player/BSPlayerCharacter.h"

bool UBSSceneIndex::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UBSSceneIndex::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	Rebuild();
}

UBSSceneIndex* UBSSceneIndex::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<UBSSceneIndex>() : nullptr;
}

void UBSSceneIndex::Rebuild()
{
	ByTag.Reset();
	const UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	LastRebuild = World->GetTimeSeconds();
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		for (const FName Tag : It->Tags)
		{
			ByTag.FindOrAdd(Tag).AddUnique(*It);
		}
	}
}

TArray<AActor*> UBSSceneIndex::FindAll(FName Tag)
{
	TArray<AActor*> Result;
	if (Tag.IsNone())
	{
		return Result;
	}
	const FString Prefix = Tag.ToString() + TEXT("_");
	const auto Collect = [this, Tag, &Prefix, &Result]()
	{
		for (const TPair<FName, TArray<TWeakObjectPtr<AActor>>>& Pair : ByTag)
		{
			if (Pair.Key != Tag && !Pair.Key.ToString().StartsWith(Prefix))
			{
				continue;
			}
			for (const TWeakObjectPtr<AActor>& Actor : Pair.Value)
			{
				if (Actor.IsValid())
				{
					Result.AddUnique(Actor.Get());
				}
			}
		}
	};
	Collect();
	// Actors spawned after the first pass; at most one rescan per five seconds.
	if (Result.IsEmpty() && GetWorld() && GetWorld()->GetTimeSeconds() - LastRebuild > 5.0)
	{
		Rebuild();
		Collect();
	}
	return Result;
}

AActor* UBSSceneIndex::Find(FName Tag)
{
	if (const TArray<TWeakObjectPtr<AActor>>* Exact = ByTag.Find(Tag))
	{
		for (const TWeakObjectPtr<AActor>& Actor : *Exact)
		{
			if (Actor.IsValid())
			{
				return Actor.Get();
			}
		}
	}
	const TArray<AActor*> Loose = FindAll(Tag);
	return Loose.IsEmpty() ? nullptr : Loose[0];
}

bool UBSSceneIndex::GetMarker(FName Tag, FTransform& OutFloor)
{
	const AActor* Marker = Find(Tag);
	if (!Marker)
	{
		return false;
	}
	OutFloor = FTransform(FRotator(0.0, Marker->GetActorRotation().Yaw, 0.0), Marker->GetActorLocation());
	return true;
}

bool UBSSceneIndex::HasVariant(FName Variant)
{
	return !Variant.IsNone() && !FindAll(FName(*(TEXT("Variant.") + Variant.ToString()))).IsEmpty();
}

ABSCreatureCharacter* UBSSceneIndex::GetCreature(bool bSpawnIfMissing)
{
	if (Creature.IsValid())
	{
		return Creature.Get();
	}
	UWorld* World = GetWorld();
	if (!World)
	{
		return nullptr;
	}
	for (TActorIterator<ABSCreatureCharacter> It(World); It; ++It)
	{
		Creature = *It;
		return *It;
	}
	if (!bSpawnIfMissing)
	{
		return nullptr;
	}
	UClass* Class = UBSProjectSettings::Get()->CreatureClass.LoadSynchronous();
	if (!Class || !Class->IsChildOf(ABSCreatureCharacter::StaticClass()))
	{
		Class = ABSCreatureCharacter::StaticClass();
	}
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	// Below the map; it is hidden (bStartHidden) and is moved before it is ever shown.
	Creature = World->SpawnActor<ABSCreatureCharacter>(Class, FTransform(FVector(0.0, 0.0, -5000.0)), Params);
	return Creature.Get();
}

ABSPlayerCharacter* UBSSceneIndex::GetPlayer(const UObject* WorldContext)
{
	return Cast<ABSPlayerCharacter>(UGameplayStatics::GetPlayerPawn(WorldContext, 0));
}

bool UBSSceneIndex::GetPlayerView(const UWorld* World, FVector& OutLocation, FRotator& OutRotation)
{
	const APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
	if (!Controller)
	{
		return false;
	}
	Controller->GetPlayerViewPoint(OutLocation, OutRotation);
	return true;
}

bool UBSSceneIndex::IsPointInView(const UWorld* World, const FVector& Point, float MarginScale)
{
	const APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
	if (!Controller || !Controller->PlayerCameraManager)
	{
		return false;
	}
	FVector Eye;
	FRotator Rotation;
	Controller->GetPlayerViewPoint(Eye, Rotation);
	const FVector Local = Rotation.UnrotateVector(Point - Eye);
	if (Local.X <= 1.0)
	{
		return false;
	}
	double Aspect = 16.0 / 9.0;
	if (const UGameViewportClient* Viewport = World->GetGameViewport())
	{
		FVector2D Size;
		Viewport->GetViewportSize(Size);
		if (Size.X > 1.0 && Size.Y > 1.0)
		{
			Aspect = Size.X / Size.Y;
		}
	}
	const double TanX = FMath::Tan(FMath::DegreesToRadians(Controller->PlayerCameraManager->GetFOVAngle() * 0.5)) * MarginScale;
	const double TanY = TanX / Aspect;
	return FMath::Abs(Local.Y) <= Local.X * TanX && FMath::Abs(Local.Z) <= Local.X * TanY;
}

bool UBSSceneIndex::IsPointUnoccluded(const UWorld* World, const FVector& Point, const AActor* IgnoredActor)
{
	FVector Eye;
	FRotator Rotation;
	if (!GetPlayerView(World, Eye, Rotation))
	{
		return false;
	}
	FCollisionQueryParams Params(SCENE_QUERY_STAT(BSViewTrace), false);
	Params.bReturnPhysicalMaterial = true;
	Params.AddIgnoredActor(IgnoredActor);
	Params.AddIgnoredActor(GetPlayer(World));
	const FVector Direction = (Point - Eye).GetSafeNormal();
	FVector Start = Eye;
	for (int32 Pass = 0; Pass < 4; ++Pass)
	{
		FHitResult Hit;
		if (!World->LineTraceSingleByChannel(Hit, Start, Point, ECC_Visibility, Params))
		{
			return true;
		}
		// Windows and door glass let light through.
		if (UBSAudioSubsystem::SurfaceFromPhysMat(Hit.PhysMaterial.Get()) != EBSSurface::Glass)
		{
			return false;
		}
		Start = Hit.ImpactPoint + Direction * 4.0;
		if (FVector::DotProduct(Point - Start, Direction) <= 0.0)
		{
			return true;
		}
	}
	return false;
}

bool UBSSceneIndex::IsPointVisibleToPlayer(const UWorld* World, const FVector& Point, const AActor* IgnoredActor)
{
	return IsPointInView(World, Point) && IsPointUnoccluded(World, Point, IgnoredActor);
}

bool UBSSceneIndex::IsFigureVisibleToPlayer(const UWorld* World, const FVector& Feet, float Height, const AActor* IgnoredActor)
{
	FVector Eye;
	FRotator Rotation;
	if (!GetPlayerView(World, Eye, Rotation))
	{
		return false;
	}
	// Head, chest, feet, and both shoulders: a door edge that hides the middle still shows an arm.
	const FVector Side = FVector::CrossProduct(FVector::UpVector, (Feet - Eye).GetSafeNormal2D()) * 28.0;
	const FVector Points[] =
	{
		Feet + FVector(0.0, 0.0, Height - 12.0),
		Feet + FVector(0.0, 0.0, Height * 0.6),
		Feet + FVector(0.0, 0.0, 12.0),
		Feet + FVector(0.0, 0.0, Height * 0.75) + Side,
		Feet + FVector(0.0, 0.0, Height * 0.75) - Side
	};
	for (const FVector& Point : Points)
	{
		if (IsPointVisibleToPlayer(World, Point, IgnoredActor))
		{
			return true;
		}
	}
	return false;
}

float UBSSceneIndex::GetViewAngle(const UWorld* World, const FVector& Point)
{
	FVector Eye;
	FRotator Rotation;
	if (!GetPlayerView(World, Eye, Rotation))
	{
		return 180.f;
	}
	const double Dot = FVector::DotProduct(Rotation.Vector(), (Point - Eye).GetSafeNormal());
	return static_cast<float>(FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Dot, -1.0, 1.0))));
}

bool UBSSceneIndex::ProjectToFloor(const UWorld* World, const FVector& Point, FVector& OutFloor)
{
	if (!World)
	{
		return false;
	}
	FCollisionQueryParams Params(SCENE_QUERY_STAT(BSFloor), false);
	Params.AddIgnoredActor(GetPlayer(World));
	FHitResult Hit;
	if (!World->LineTraceSingleByChannel(Hit, Point + FVector(0.0, 0.0, 60.0), Point - FVector(0.0, 0.0, 260.0), ECC_WorldStatic, Params))
	{
		return false;
	}
	OutFloor = Hit.ImpactPoint;
	return Hit.ImpactNormal.Z > 0.7;
}

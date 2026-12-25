#include "AI/BSPatrolPoint.h"

#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"

const FName ABSPatrolPoint::MarkerRoute(TEXT("Marker"));

ABSPatrolPoint::ABSPatrolPoint()
{
	PrimaryActorTick.bCanEverTick = false;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	RootComponent->SetMobility(EComponentMobility::Static);
	SetActorEnableCollision(false);
}

TArray<ABSPatrolPoint*> ABSPatrolPoint::GetRoute(const UWorld* World, FName Route)
{
	TArray<ABSPatrolPoint*> Points;
	if (!World || Route.IsNone() || Route == MarkerRoute)
	{
		return Points;
	}
	for (TActorIterator<ABSPatrolPoint> It(World); It; ++It)
	{
		if (It->Route == Route)
		{
			Points.Add(*It);
		}
	}
	Points.Sort([](const ABSPatrolPoint& A, const ABSPatrolPoint& B) { return A.Order < B.Order; });
	return Points;
}

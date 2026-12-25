// Patrol point, and with Route = "Marker" a named place for scripted figures.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "BSPatrolPoint.generated.h"

UCLASS()
class BLINDSPOT_API ABSPatrolPoint : public AActor
{
	GENERATED_BODY()
public:
	ABSPatrolPoint();

	static const FName MarkerRoute;

	/** Points of one route form a loop. "Marker" is never patrolled. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName Route = NAME_None;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") int32 Order = 0;

	bool IsMarker() const { return Route == MarkerRoute; }

	/** Points of a route sorted by Order. */
	static TArray<ABSPatrolPoint*> GetRoute(const UWorld* World, FName Route);
};

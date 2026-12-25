// A figure that is only looked at: Elif, seen from behind. Spawned by horror events, never interacts.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "BSApparition.generated.h"

class USkeletalMeshComponent;

UCLASS(NotPlaceable, Transient)
class BLINDSPOT_API ABSApparition : public AActor
{
	GENERATED_BODY()
public:
	ABSApparition();

	/** Elif's mesh and clip exist in this build. Checked once. */
	static bool IsElifAvailable();
	/** Null when the assets are missing. Floor yaw = the direction she faces. */
	static ABSApparition* SpawnElif(UWorld* World, const FTransform& Floor);

	static constexpr float FigureHeight = 168.f;

private:
	UPROPERTY(VisibleAnywhere, Category = "BlindSpot") TObjectPtr<USkeletalMeshComponent> Body;
};

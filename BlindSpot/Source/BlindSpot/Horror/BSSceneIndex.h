// Finds placed actors by tag (see SourceArt/Layouts/REQUIREMENTS.md) and answers "can the player see this place?".
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "BSSceneIndex.generated.h"

class ABSCreatureCharacter;
class ABSPlayerCharacter;

UCLASS()
class BLINDSPOT_API UBSSceneIndex : public UWorldSubsystem
{
	GENERATED_BODY()
public:
	static UBSSceneIndex* Get(const UObject* WorldContext);

	/** Actor with exactly this tag. */
	AActor* Find(FName Tag);
	template <typename TActor>
	TActor* FindOf(FName Tag)
	{
		for (AActor* Actor : FindAll(Tag))
		{
			if (TActor* Typed = Cast<TActor>(Actor))
			{
				return Typed;
			}
		}
		return nullptr;
	}
	/** Actors with the tag or with "<Tag>_...". */
	TArray<AActor*> FindAll(FName Tag);
	/** Floor transform of a marker. */
	bool GetMarker(FName Tag, FTransform& OutFloor);
	bool HasVariant(FName Variant);

	/** The creature of this map; spawned out of sight when the map has none. */
	ABSCreatureCharacter* GetCreature(bool bSpawnIfMissing);

	// --- player and view -------------------------------------------------------------------------------------
	static ABSPlayerCharacter* GetPlayer(const UObject* WorldContext);
	static bool GetPlayerView(const UWorld* World, FVector& OutLocation, FRotator& OutRotation);
	/** Inside the view frustum, widened by MarginScale. No occlusion. */
	static bool IsPointInView(const UWorld* World, const FVector& Point, float MarginScale = 1.1f);
	/** Straight line from the camera to the point; glass does not block. */
	static bool IsPointUnoccluded(const UWorld* World, const FVector& Point, const AActor* IgnoredActor);
	static bool IsPointVisibleToPlayer(const UWorld* World, const FVector& Point, const AActor* IgnoredActor);
	/** Any part of a standing figure is visible. */
	static bool IsFigureVisibleToPlayer(const UWorld* World, const FVector& Feet, float Height, const AActor* IgnoredActor);
	/** Angle in degrees between the view direction and the point. */
	static float GetViewAngle(const UWorld* World, const FVector& Point);
	/** Drops a point onto the floor. */
	static bool ProjectToFloor(const UWorld* World, const FVector& Point, FVector& OutFloor);

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

private:
	void Rebuild();

	TMap<FName, TArray<TWeakObjectPtr<AActor>>> ByTag;
	TWeakObjectPtr<ABSCreatureCharacter> Creature;
	double LastRebuild = -100.0;
};

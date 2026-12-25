#pragma once

#include "CoreMinimal.h"
#include "Core/BSInterfaces.h"
#include "GameFramework/Actor.h"
#include "BSSaveableActor.generated.h"

/** Placed actor whose state survives a save. The map builder fills PersistentId with the layout id. */
UCLASS(Abstract)
class BLINDSPOT_API ABSSaveableActor : public AActor, public IBSSaveable
{
	GENERATED_BODY()

public:
	ABSSaveableActor();

	/** Unique per map. None = not saved. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot|Save")
	FName PersistentId;

	virtual FName GetSaveId_Implementation() const override;
};

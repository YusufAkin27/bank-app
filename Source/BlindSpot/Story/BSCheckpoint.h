// Saves once when the player arrives. A safe zone also allows manual saving and calms the tension.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "BSCheckpoint.generated.h"

class UBoxComponent;
class UPrimitiveComponent;

UCLASS()
class BLINDSPOT_API ABSCheckpoint : public AActor
{
	GENERATED_BODY()
public:
	ABSCheckpoint();

	/** Half size in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FVector Extent = FVector(150.0, 150.0, 130.0);
	/** Same name as the tag of a BSPlayerStart. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName CheckpointId;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") bool bSafeZone = false;

	virtual void OnConstruction(const FTransform& Transform) override;

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION() void HandleBegin(UPrimitiveComponent* Mine, AActor* Other, UPrimitiveComponent* OtherComponent, int32 BodyIndex, bool bFromSweep, const FHitResult& Sweep);
	UFUNCTION() void HandleEnd(UPrimitiveComponent* Mine, AActor* Other, UPrimitiveComponent* OtherComponent, int32 BodyIndex);
	void Update();

	UPROPERTY(VisibleAnywhere, Category = "BlindSpot") TObjectPtr<UBoxComponent> Box;
	FTimerHandle Timer;
	bool bInside = false;
};

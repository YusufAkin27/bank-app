// Box that sets a story flag when the player is inside.
#pragma once

#include "CoreMinimal.h"
#include "Interaction/BSSaveableActor.h"
#include "BSStoryTrigger.generated.h"

class UBoxComponent;
class UPrimitiveComponent;

UCLASS()
class BLINDSPOT_API ABSStoryTrigger : public ABSSaveableActor
{
	GENERATED_BODY()
public:
	ABSStoryTrigger();

	/** Half size in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FVector Extent = FVector(100.0, 100.0, 120.0);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName SetFlag;
	/** Waits for this flag; a player who already stands inside then triggers it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName RequiredFlag;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") bool bOnce = true;

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void CaptureState_Implementation(FBSActorState& OutState) const override;
	virtual void RestoreState_Implementation(const FBSActorState& State) override;

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION() void HandleBegin(UPrimitiveComponent* Mine, AActor* Other, UPrimitiveComponent* OtherComponent, int32 BodyIndex, bool bFromSweep, const FHitResult& Sweep);
	UFUNCTION() void HandleEnd(UPrimitiveComponent* Mine, AActor* Other, UPrimitiveComponent* OtherComponent, int32 BodyIndex);
	void Try();

	UPROPERTY(VisibleAnywhere, Category = "BlindSpot") TObjectPtr<UBoxComponent> Box;
	FTimerHandle Waiting;
	bool bFired = false;
};

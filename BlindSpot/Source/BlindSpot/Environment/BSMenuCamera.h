#pragma once

#include "CoreMinimal.h"
#include "Camera/CameraActor.h"
#include "BSMenuCamera.generated.h"

/** Slow camera move behind the main menu: from A to B and back, for ever. */
UCLASS()
class BLINDSPOT_API ABSMenuCamera : public ACameraActor
{
	GENERATED_BODY()

public:
	ABSMenuCamera();

	/** World locations. When both are zero the camera breathes at its own place. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FVector A = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FVector B = FVector::ZeroVector;
	/** One way. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot", meta = (Units = "s")) float Seconds = 40.f;
	/** Added to the actor's rotation at B. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Camera") FRotator TurnAtB = FRotator::ZeroRotator;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Camera", meta = (Units = "deg")) float FieldOfView = 72.f;
	/** Handheld drift in degrees. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Camera") float DriftDegrees = 0.25f;

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	void TakeView();

	FTransform Origin;
	FTimerHandle ViewTimer;
	float Elapsed = 0.f;
};

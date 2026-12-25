#pragma once

#include "CoreMinimal.h"
#include "Interaction/BSSaveableActor.h"
#include "BSPropAnimator.generated.h"

class UAudioComponent;
class UStaticMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FBSMotionFinished, FName, Motion);

/** Object that moves by itself when a horror event says so. Ticks only during the movement. */
UCLASS()
class BLINDSPOT_API ABSPropAnimator : public ABSSaveableActor
{
	GENERATED_BODY()

public:
	ABSPropAnimator();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> Mesh;
	/** Nudge, Roll, Rock or Swing; used when Play gets None. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName Motion = TEXT("Nudge");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName PropId;

	/** Rolls along the actor's +X. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Motion", meta = (Units = "cm")) float RollDistance = 170.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Motion", meta = (Units = "cm")) float NudgeDistance = 22.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Motion", meta = (Units = "deg")) float RockDegrees = 8.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Motion", meta = (Units = "deg")) float SwingDegrees = 16.f;
	/** Replaces the motion's own sound. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Motion") FName CueOverride;

	/** Ignored while a movement is running. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void Play(FName InMotion);
	/** Ends the movement where the object is. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void Stop();
	UFUNCTION(BlueprintPure, Category = "BlindSpot") bool IsPlaying() const { return Active != EMotion::None; }

	UPROPERTY(BlueprintAssignable, Category = "BlindSpot") FBSMotionFinished OnMotionFinished;

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual FName GetSaveId_Implementation() const override;
	virtual void CaptureState_Implementation(FBSActorState& OutState) const override;
	virtual void RestoreState_Implementation(const FBSActorState& State) override;

protected:
	virtual void BeginPlay() override;

private:
	enum class EMotion : uint8 { None, Nudge, Roll, Rock, Swing };

	/** Free way along Direction, at most Wanted. */
	float MeasureFreeWay(const FVector& Direction, float Wanted) const;
	void Finish();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> MeshComponent;
	TWeakObjectPtr<UAudioComponent> Sound;
	FTransform Home;
	FTransform Start;
	FVector Travel = FVector::ZeroVector;
	FName ActiveName;
	EMotion Active = EMotion::None;
	float Elapsed = 0.f;
	float Duration = 1.f;
	float Turn = 0.f;
	bool bCreakArmed = false;
};

// Placed looping (or repeating) local sound source.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "BSAmbientEmitter.generated.h"

class UAudioComponent;
class USceneComponent;

UCLASS()
class BLINDSPOT_API ABSAmbientEmitter : public AActor
{
	GENERATED_BODY()
public:
	ABSAmbientEmitter();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName CueId;
	/** Audible distance in cm; 0 = the value of the cue. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") float Radius = 0.f;
	/** Mean pause between plays when the cue is not a loop. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") float RepeatSeconds = 14.f;

	/** Used by "the clocks stop". */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void SetPlaying(bool bPlay, float FadeSeconds = 0.4f);
	bool IsPlaying() const { return bWanted; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void StartSound();

	UPROPERTY(VisibleAnywhere, Category = "BlindSpot") TObjectPtr<USceneComponent> Root;
	TWeakObjectPtr<UAudioComponent> Sound;
	FTimerHandle Timer;
	bool bWanted = false;
};

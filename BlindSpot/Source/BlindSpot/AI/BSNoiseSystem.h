// World noise bus. Everything that makes a sound the Witness could hear reports here.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Core/BSTypes.h"
#include "BSNoiseSystem.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FBSOnNoise, const FBSNoiseEvent&, Noise);

UCLASS()
class BLINDSPOT_API UBSNoiseSystem : public UWorldSubsystem
{
	GENERATED_BODY()
public:
	/** Missing Radius / WorldTime are filled in. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Noise")
	void ReportNoise(const FBSNoiseEvent& Noise);

	/** Loudness 0..1; the audible radius follows from the type. Safe with a null world. */
	static void MakeNoise(const UObject* WorldContext, FVector Location, float Loudness, EBSNoiseType Type, AActor* Source);

	/** What a listener at Location perceives, 0..1, after distance, walls and rain. */
	float GetPerceivedLoudness(const FBSNoiseEvent& Noise, const FVector& Listener, const AActor* IgnoredListener) const;

	/** Rain and machinery cover footsteps. 0 = silent interior, 1 = heavy rain. Set by the audio subsystem per area. */
	void SetMasking(float InMasking) { Masking = FMath::Clamp(InMasking, 0.f, 1.f); }
	float GetMasking() const { return Masking; }

	/** Newest first, at most 16 entries. */
	const TArray<FBSNoiseEvent>& GetRecent() const { return Recent; }

	UPROPERTY(BlueprintAssignable, Category = "BlindSpot|Noise")
	FBSOnNoise OnNoise;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	UPROPERTY(Transient) TArray<FBSNoiseEvent> Recent;
	float Masking = 0.f;
};

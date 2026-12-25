// Reality Stability of the player (0-100) and what an unstable mind hears. Never blocks progress.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/Logic/RealityModel.h"
#include "BSRealityComponent.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FBSStabilityChanged, float, Stability);

UCLASS(ClassGroup = (BlindSpot))
class BLINDSPOT_API UBSRealityComponent : public UActorComponent
{
	GENERATED_BODY()
public:
	UBSRealityComponent();

	UFUNCTION(BlueprintPure, Category = "BlindSpot|Reality") float GetStability() const { return Model.Get(); }
	/** 0 = normal, 1 = nothing can be trusted. For post process and UI. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Reality") float GetDistortion() const { return Model.Distortion(); }
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Reality") void ApplyLoss(float Amount, FName Reason);
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Reality") void Recover(float Amount, FName Reason);
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Reality") void SetStability(float Value);

	UPROPERTY(BlueprintAssignable, Category = "BlindSpot|Reality") FBSStabilityChanged OnStabilityChanged;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void Update();
	void Publish(bool bForce);
	void PlayFalseSound();

	BSLogic::RealityModel Model;
	FTimerHandle Timer;
	float LastPublished = 100.f;
	float UntilFalseSound = 60.f;
	float UntilVariant = 90.f;
	FName LastFalseSound;
};

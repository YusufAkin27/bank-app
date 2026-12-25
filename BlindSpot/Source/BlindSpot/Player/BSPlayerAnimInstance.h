// Procedural pose for the player body and the first-person arms. Needs no AnimBlueprint and no clips,
// only a skeleton with the usual UE bone names (pelvis, thigh_l, calf_l, foot_l, upperarm_r, ...).
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "BSPlayerAnimInstance.generated.h"

/** World-space goals for the hands. Alpha 0 = hand is free. */
USTRUCT(BlueprintType)
struct FBSHandIK
{
	GENERATED_BODY()
	/** Doors, drawers and pickups. */
	UPROPERTY(BlueprintReadOnly, Category = "Hands") FTransform LeftTarget;
	UPROPERTY(BlueprintReadOnly, Category = "Hands") float LeftAlpha = 0.f;
	/** Flashlight grip; +X is the beam. */
	UPROPERTY(BlueprintReadOnly, Category = "Hands") FTransform RightTarget;
	UPROPERTY(BlueprintReadOnly, Category = "Hands") float RightAlpha = 0.f;
};

/** Everything the pose depends on, written by the character once per frame. */
USTRUCT(BlueprintType)
struct FBSPlayerAnimState
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly, Category = "Animation") FBSHandIK Hands;
	/** Horizontal velocity direction in world space; zero when standing. */
	UPROPERTY(BlueprintReadOnly, Category = "Animation") FVector MoveDirection = FVector::ZeroVector;
	UPROPERTY(BlueprintReadOnly, Category = "Animation") float LeftFootCycle = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Animation") float StrideWeight = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Animation") float StepLength = 72.f;
	UPROPERTY(BlueprintReadOnly, Category = "Animation") float RunAlpha = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Animation") float CrouchAlpha = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Animation") float LeanAlpha = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Animation") float BagAlpha = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Animation") float ViewPitch = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Animation") bool bSeated = false;
	UPROPERTY(BlueprintReadOnly, Category = "Animation") bool bDead = false;
};

struct FBSPlayerAnimProxy : public FAnimInstanceProxy
{
	FBSPlayerAnimProxy() = default;
	explicit FBSPlayerAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

protected:
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

private:
	FBSPlayerAnimState State;
	FTransform ComponentToWorld;
};

UCLASS(Transient)
class BLINDSPOT_API UBSPlayerAnimInstance : public UAnimInstance
{
	GENERATED_BODY()
public:
	/** Game thread, from the proxy's PreUpdate. NativeUpdateAnimation runs after it, which would show the hands a frame late. */
	void GatherState();

	/** Also readable from an AnimBlueprint derived from this class. */
	UPROPERTY(Transient, BlueprintReadOnly, Category = "Animation") FBSPlayerAnimState State;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
};

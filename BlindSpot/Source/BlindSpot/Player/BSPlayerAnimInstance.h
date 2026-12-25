// Pose of the player body and the first-person arms. Needs no AnimBlueprint, only a skeleton with the usual UE bone names
// (pelvis, thigh_l, calf_l, foot_l, upperarm_r, ...). Legs and spine are procedural; the arms play the clips A_Ply_* that exist
// and are procedural where one is missing. Hands are then moved to their real targets.
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "BSPlayerAnimInstance.generated.h"

class UAnimSequence;

/** Clips of the arms: A_Ply_<Name>, listed in BSPlayerAnimInstance.cpp. */
UENUM(BlueprintType)
enum class EBSPlayerAnim : uint8
{
	None, Idle, Walk, Run, FlashlightHold, FlashlightToggle, BatteryChange, DoorGrip, DoorPush, DrawerOpen, KeyUse, Pickup,
	PhotoInspect, DocumentRead, LockerHide, Recoil
};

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
	/** One-shot over the arms; it fades out when this changes. */
	UPROPERTY(BlueprintReadOnly, Category = "Animation") EBSPlayerAnim Action = EBSPlayerAnim::None;
	/** Grows with every action, so that the same clip can follow itself. */
	UPROPERTY(BlueprintReadOnly, Category = "Animation") int32 ActionSerial = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Animation") bool bSeated = false;
	UPROPERTY(BlueprintReadOnly, Category = "Animation") bool bDead = false;
};

struct FBSPlayerAnimProxy : public FAnimInstanceProxy
{
	FBSPlayerAnimProxy() = default;
	explicit FBSPlayerAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	/** Where the torch sits in the bone prop_r, read from the first frame of the hold clip. False until that was evaluated. */
	bool GetTorchInProp(FTransform& OutTransform) const;

protected:
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual void Update(float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

private:
	struct FLayer
	{
		EBSPlayerAnim Anim = EBSPlayerAnim::None;
		const UAnimSequence* Clip = nullptr;
		int32 Serial = 0;
		float Time = 0.f;
		float Alpha = 0.f;
	};

	const UAnimSequence* FindClip(EBSPlayerAnim Anim) const { return Clips[static_cast<int32>(Anim)]; }

	FBSPlayerAnimState State;
	FTransform ComponentToWorld;
	/** By EBSPlayerAnim; kept alive by the instance. */
	const UAnimSequence* Clips[static_cast<int32>(EBSPlayerAnim::Recoil) + 1] = {};
	/** Actions, oldest first. */
	TArray<FLayer, TInlineAllocator<3>> Layers;
	int32 SeenSerial = 0;
	float LoopTime = 0.f;
	FTransform TorchInProp;
	bool bTorchKnown = false;
};

UCLASS(Transient)
class BLINDSPOT_API UBSPlayerAnimInstance : public UAnimInstance
{
	GENERATED_BODY()
public:
	/** Game thread, from the proxy's PreUpdate. NativeUpdateAnimation runs after it, which would show the hands a frame late. */
	void GatherState();
	/** 0 when the clip is missing. */
	float GetClipSeconds(EBSPlayerAnim Anim) const;

	virtual void NativeInitializeAnimation() override;
	virtual void NativePostEvaluateAnimation() override;

	/** Also readable from an AnimBlueprint derived from this class. */
	UPROPERTY(Transient, BlueprintReadOnly, Category = "Animation") FBSPlayerAnimState State;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;

private:
	friend struct FBSPlayerAnimProxy;

	UPROPERTY(Transient) TMap<EBSPlayerAnim, TObjectPtr<UAnimSequence>> Clips;
	bool bTorchPlaced = false;
};

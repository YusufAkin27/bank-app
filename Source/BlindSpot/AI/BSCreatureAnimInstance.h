// Native playback of the Witness clips with cross-fades. No AnimBlueprint asset is needed.
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "AI/BSCreatureCharacter.h"
#include "BSCreatureAnimInstance.generated.h"

class UAnimSequence;

/** Evaluates a small stack of clips on the animation worker thread. */
struct FBSCreatureAnimProxy : public FAnimInstanceProxy
{
	FBSCreatureAnimProxy() = default;
	explicit FBSCreatureAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

protected:
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual void Update(float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

private:
	struct FLayer
	{
		const UAnimSequence* Clip = nullptr;
		double Time = 0.0;
		float Alpha = 1.f;
		float FadeSeconds = 0.25f;
		float Rate = 1.f;
		bool bLoop = true;
		bool bLocomotion = false;
		float StepPairs = 1.f;
	};

	static void EvaluateLayer(const FLayer& Layer, FPoseContext& Output);
	void ApplyHeadLook(FPoseContext& Output) const;

	/** Oldest first; each layer is blended over the result of the ones below. */
	TArray<FLayer, TInlineAllocator<4>> Layers;

	// Written on the game thread in PreUpdate.
	const UAnimSequence* WantedClip = nullptr;
	float WantedRate = 1.f;
	float WantedFade = 0.25f;
	bool bWantedLoop = true;
	bool bWantedLocomotion = false;
	float WantedStepPairs = 1.f;
	uint32 WantedSerial = 0;
	uint32 PlayedSerial = 0;
	/** Yaw/pitch of the head relative to the body, degrees. */
	FVector2D WantedHead = FVector2D::ZeroVector;
	FVector2D Head = FVector2D::ZeroVector;
	FName NeckBone;
	FName HeadBone;
};

UCLASS(Transient)
class BLINDSPOT_API UBSCreatureAnimInstance : public UAnimInstance
{
	GENERATED_BODY()
public:
	UPROPERTY(EditAnywhere, Category = "BlindSpot") FName NeckBone = TEXT("neck_01");
	UPROPERTY(EditAnywhere, Category = "BlindSpot") FName HeadBone = TEXT("head");

	virtual void NativeInitializeAnimation() override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

	EBSCreatureAnim GetCurrent() const { return Current; }
	/** Length of this very clip, 0 when it is missing. */
	float GetClipSeconds(EBSCreatureAnim Anim) const;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;

private:
	friend struct FBSCreatureAnimProxy;

	void LoadClips();
	/** What the body should do, before missing clips are replaced. */
	EBSCreatureAnim Choose(const ABSCreatureCharacter& Creature, float Speed) const;
	/** The clip itself or the nearest one that exists. */
	EBSCreatureAnim Resolve(EBSCreatureAnim Wanted) const;
	/** Now and then another way of standing still. */
	EBSCreatureAnim NextIdle(float DeltaSeconds);

	UPROPERTY(Transient) TMap<EBSCreatureAnim, TObjectPtr<UAnimSequence>> Clips;
	EBSCreatureAnim Current = EBSCreatureAnim::Auto;
	EBSCreatureAnim IdleVariant = EBSCreatureAnim::Idle;
	float IdleLeft = 0.f;
	float Rate = 1.f;
	float Fade = 0.25f;
	uint32 Serial = 0;
	uint32 SeenAction = 0;
	FVector2D HeadAngles = FVector2D::ZeroVector;
};

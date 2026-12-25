// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "BonePose.h"
#include "Animation/AnimCurveTypes.h"
#include "Animation/AnimationAsset.h"
#include "UObject/Object.h"
struct FAnimInstanceProxy; class UAnimInstance;
struct FAnimationBaseContext { FAnimInstanceProxy* AnimInstanceProxy; };
struct FPoseContext : FAnimationBaseContext { FCompactPose Pose; FBlendedCurve Curve; UE::Anim::FStackAttributeContainer CustomAttributes; explicit FPoseContext(const FPoseContext& SourceContext, bool bInOverrideExpectsAdditivePose = false); FPoseContext(FAnimInstanceProxy*, bool = false); FPoseContext& operator=(const FPoseContext&); void ResetToRefPose(); bool ExpectsAdditivePose() const; };

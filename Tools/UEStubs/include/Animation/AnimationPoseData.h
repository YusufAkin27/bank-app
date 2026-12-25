// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "BonePose.h"
#include "Animation/AnimCurveTypes.h"
struct FPoseContext;
struct FAnimationPoseData { FAnimationPoseData(FPoseContext&); FAnimationPoseData(FCompactPose&, FBlendedCurve&, UE::Anim::FStackAttributeContainer&); FAnimationPoseData(const FAnimationPoseData&) = delete; const FCompactPose& GetPose() const; FCompactPose& GetPose(); };

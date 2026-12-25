// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Animation/AnimationPoseData.h"
class FAnimationRuntime { public: static void BlendTwoPosesTogether(const FAnimationPoseData& SourcePoseOneData, const FAnimationPoseData& SourcePoseTwoData, const float WeightOfPoseOne, FAnimationPoseData& OutAnimationPoseData); };

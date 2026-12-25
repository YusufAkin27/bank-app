// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Animation/AnimationAsset.h"
class UAnimSequenceBase : public UAnimationAsset { UE_STUB_CLASS(UAnimSequenceBase, UAnimationAsset) float RateScale; bool bLoop; virtual void GetAnimationPose(struct FAnimationPoseData& OutPoseData, const FAnimExtractContext& ExtractionContext) const; };

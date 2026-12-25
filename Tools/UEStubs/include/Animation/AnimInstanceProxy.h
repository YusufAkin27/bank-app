// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimInstance.h"
#include "BoneContainer.h"
struct FAnimInstanceProxy { UE_STUB_STRUCT(FAnimInstanceProxy) FAnimInstanceProxy(); FAnimInstanceProxy(UAnimInstance* Instance); virtual ~FAnimInstanceProxy(); FAnimInstanceProxy(const FAnimInstanceProxy&) = default; const FBoneContainer& GetRequiredBones() const; USkeleton* GetSkeleton(); UObject* GetAnimInstanceObject(); const FTransform& GetComponentTransform() const; float GetDeltaSeconds() const; bool HasRootNode() const; protected: virtual void Initialize(UAnimInstance*); virtual void Uninitialize(UAnimInstance*); virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds); virtual void Update(float DeltaSeconds); virtual bool Evaluate(FPoseContext& Output); virtual void PostUpdate(UAnimInstance*) const; virtual void PreEvaluateAnimation(UAnimInstance*); virtual void PostEvaluate(UAnimInstance*); };

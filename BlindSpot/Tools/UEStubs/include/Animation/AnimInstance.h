// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "Animation/AnimationAsset.h"
#include "Engine/EngineTypes.h"
struct FAnimInstanceProxy; class USkeletalMeshComponent;
namespace ERootMotionMode { enum Type : int { NoRootMotionExtraction, IgnoreRootMotion, RootMotionFromEverything, RootMotionFromMontagesOnly }; }
class UAnimInstance : public UObject { UE_STUB_CLASS(UAnimInstance, UObject) TObjectPtr<USkeleton> CurrentSkeleton; TEnumAsByte<ERootMotionMode::Type> RootMotionMode; AActor* GetOwningActor() const; APawn* TryGetPawnOwner() const; USkeletalMeshComponent* GetSkelMeshComponent() const; USkeletalMeshComponent* GetOwningComponent() const; float Montage_Play(class UAnimMontage*, float = 1.f); virtual void NativeInitializeAnimation(); virtual void NativeUpdateAnimation(float DeltaSeconds); virtual void NativeThreadSafeUpdateAnimation(float); virtual void NativePostEvaluateAnimation(); virtual void NativeUninitializeAnimation(); virtual void NativeBeginPlay(); template<class T> T& GetProxyOnGameThread() { return *(T*)nullptr; } template<class T> T& GetProxyOnAnyThread() { return *(T*)nullptr; } virtual UWorld* GetWorld() const override; protected: virtual FAnimInstanceProxy* CreateAnimInstanceProxy(); virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy*); };

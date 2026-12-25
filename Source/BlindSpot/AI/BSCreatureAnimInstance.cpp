#include "AI/BSCreatureAnimInstance.h"

#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/Skeleton.h"
#include "AnimationRuntime.h"
#include "BoneContainer.h"
#include "BonePose.h"

DEFINE_LOG_CATEGORY_STATIC(LogBSCreatureAnim, Log, All);

namespace
{
	struct FBSClipInfo
	{
		EBSCreatureAnim Anim;
		const TCHAR* Asset;
	};

	const FBSClipInfo GClips[] =
	{
		{ EBSCreatureAnim::Idle, TEXT("A_Wit_Idle") },
		{ EBSCreatureAnim::Walk, TEXT("A_Wit_Walk") },
		{ EBSCreatureAnim::Run, TEXT("A_Wit_Run") },
		{ EBSCreatureAnim::Search, TEXT("A_Wit_Search") },
		{ EBSCreatureAnim::Observe, TEXT("A_Wit_Observe") },
		{ EBSCreatureAnim::Attack, TEXT("A_Wit_Attack") },
		{ EBSCreatureAnim::InspectLocker, TEXT("A_Wit_InspectLocker") },
		{ EBSCreatureAnim::Retreat, TEXT("A_Wit_Retreat") }
	};

	bool IsLooping(EBSCreatureAnim Anim)
	{
		return Anim != EBSCreatureAnim::Attack && Anim != EBSCreatureAnim::InspectLocker;
	}

	bool IsLocomotion(EBSCreatureAnim Anim)
	{
		return Anim == EBSCreatureAnim::Walk || Anim == EBSCreatureAnim::Run || Anim == EBSCreatureAnim::Retreat;
	}
}

// ---------------------------------------------------------------------------------------------- proxy

void FBSCreatureAnimProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
	const UBSCreatureAnimInstance* Source = CastChecked<UBSCreatureAnimInstance>(InAnimInstance);
	const TObjectPtr<UAnimSequence>* Clip = Source->Clips.Find(Source->Current);
	WantedClip = Clip ? Clip->Get() : nullptr;
	WantedRate = Source->Rate;
	WantedFade = Source->Fade;
	WantedSerial = Source->Serial;
	bWantedLoop = IsLooping(Source->Current);
	bWantedLocomotion = IsLocomotion(Source->Current);
	WantedHead = Source->HeadAngles;
	NeckBone = Source->NeckBone;
	HeadBone = Source->HeadBone;
}

void FBSCreatureAnimProxy::Update(float DeltaSeconds)
{
	if (WantedClip && WantedSerial != PlayedSerial)
	{
		PlayedSerial = WantedSerial;
		FLayer Next;
		Next.Clip = WantedClip;
		Next.bLoop = bWantedLoop;
		Next.bLocomotion = bWantedLocomotion;
		Next.FadeSeconds = FMath::Max(0.01f, WantedFade);
		Next.Alpha = Layers.IsEmpty() ? 1.f : 0.f;
		// Walk and run stay on the same foot across the fade.
		if (!Layers.IsEmpty() && Layers.Last().bLocomotion && Next.bLocomotion && Layers.Last().Clip->GetPlayLength() > 0.f)
		{
			Next.Time = Layers.Last().Time / Layers.Last().Clip->GetPlayLength() * WantedClip->GetPlayLength();
		}
		if (Layers.Num() >= 4)
		{
			Layers.RemoveAt(0);
			Layers[0].Alpha = 1.f;
		}
		Layers.Add(Next);
	}

	int32 FullyOpaque = 0;
	for (int32 Index = 0; Index < Layers.Num(); ++Index)
	{
		FLayer& Layer = Layers[Index];
		if (Index == Layers.Num() - 1)
		{
			Layer.Rate = WantedRate;
		}
		const double Length = Layer.Clip->GetPlayLength();
		Layer.Time += static_cast<double>(DeltaSeconds) * Layer.Rate;
		if (Length <= 0.0)
		{
			Layer.Time = 0.0;
		}
		else if (Layer.bLoop)
		{
			Layer.Time = FMath::Fmod(Layer.Time, Length);
			if (Layer.Time < 0.0)
			{
				Layer.Time += Length;
			}
		}
		else
		{
			Layer.Time = FMath::Clamp(Layer.Time, 0.0, Length);
		}
		Layer.Alpha = FMath::Min(1.f, Layer.Alpha + DeltaSeconds / Layer.FadeSeconds);
		if (Layer.Alpha >= 1.f)
		{
			FullyOpaque = Index;
		}
	}
	if (FullyOpaque > 0)
	{
		Layers.RemoveAt(0, FullyOpaque);
	}

	Head.X = FMath::FInterpTo(Head.X, WantedHead.X, DeltaSeconds, 2.2f);
	Head.Y = FMath::FInterpTo(Head.Y, WantedHead.Y, DeltaSeconds, 2.2f);
}

void FBSCreatureAnimProxy::EvaluateLayer(const FLayer& Layer, FPoseContext& Output)
{
	FAnimationPoseData PoseData(Output);
	// VERIFY-UE58: FAnimExtractContext(double, bool, FDeltaTimeRecord, bool) argument list.
	const FAnimExtractContext Extraction(Layer.Time, false, FDeltaTimeRecord(), Layer.bLoop);
	Layer.Clip->GetAnimationPose(PoseData, Extraction);
}

bool FBSCreatureAnimProxy::Evaluate(FPoseContext& Output)
{
	// VERIFY-UE58: native evaluation without a root node (same path as other native anim instances).
	if (Layers.IsEmpty())
	{
		Output.ResetToRefPose();
		return true;
	}

	EvaluateLayer(Layers[0], Output);
	for (int32 Index = 1; Index < Layers.Num(); ++Index)
	{
		FPoseContext Below(Output);
		Below = Output;
		FPoseContext Above(Output);
		EvaluateLayer(Layers[Index], Above);
		// Ease the linear fade.
		const float Eased = FMath::SmoothStep(0.f, 1.f, Layers[Index].Alpha);
		const FAnimationPoseData BelowData(Below);
		const FAnimationPoseData AboveData(Above);
		FAnimationPoseData ResultData(Output);
		FAnimationRuntime::BlendTwoPosesTogether(BelowData, AboveData, 1.f - Eased, ResultData);
	}

	ApplyHeadLook(Output);
	return true;
}

void FBSCreatureAnimProxy::ApplyHeadLook(FPoseContext& Output) const
{
	if (Head.SizeSquared() < 0.25)
	{
		return;
	}
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	const FName Names[] = { NeckBone, HeadBone };
	for (const FName Name : Names)
	{
		const int32 MeshIndex = Bones.GetPoseBoneIndexForBoneName(Name);
		if (MeshIndex == INDEX_NONE)
		{
			continue;
		}
		const FCompactPoseBoneIndex Bone = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIndex));
		if (!Bone.IsValid())
		{
			continue;
		}
		// Component rotation of the parent, by walking up the chain.
		FQuat ParentRotation = FQuat::Identity;
		for (FCompactPoseBoneIndex Parent = Bones.GetParentBoneIndex(Bone); Parent.IsValid(); Parent = Bones.GetParentBoneIndex(Parent))
		{
			ParentRotation = Output.Pose[Parent].GetRotation() * ParentRotation;
		}
		// Half of the turn in the neck, half in the head. The mesh faces +Y in component space: pitch is a turn around X.
		const FQuat Turn = FQuat(FVector::UpVector, FMath::DegreesToRadians(Head.X * 0.5))
			* FQuat(FVector::ForwardVector, FMath::DegreesToRadians(Head.Y * 0.5));
		const FQuat Local = Output.Pose[Bone].GetRotation();
		Output.Pose[Bone].SetRotation((ParentRotation.Inverse() * Turn * ParentRotation * Local).GetNormalized());
	}
}

// ---------------------------------------------------------------------------------------------- instance

FAnimInstanceProxy* UBSCreatureAnimInstance::CreateAnimInstanceProxy()
{
	return new FBSCreatureAnimProxy(this);
}

void UBSCreatureAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();
	RootMotionMode = ERootMotionMode::IgnoreRootMotion;
	if (Clips.IsEmpty())
	{
		LoadClips();
	}
	Current = Clips.Contains(EBSCreatureAnim::Idle) ? EBSCreatureAnim::Idle : EBSCreatureAnim::Auto;
	++Serial;
}

void UBSCreatureAnimInstance::LoadClips()
{
	const USkeleton* MeshSkeleton = CurrentSkeleton;
	for (const FBSClipInfo& Info : GClips)
	{
		const FString Path = FString::Printf(TEXT("/Game/BlindSpot/Characters/Witness/%s.%s"), Info.Asset, Info.Asset);
		UAnimSequence* Clip = TSoftObjectPtr<UAnimSequence>(FSoftObjectPath(Path)).LoadSynchronous();
		if (!Clip)
		{
			UE_LOG(LogBSCreatureAnim, Warning, TEXT("Animation %s is missing."), *Path);
			continue;
		}
		if (MeshSkeleton && Clip->GetSkeleton() != MeshSkeleton)
		{
			UE_LOG(LogBSCreatureAnim, Warning, TEXT("Animation %s uses another skeleton and is ignored."), *Path);
			continue;
		}
		Clips.Add(Info.Anim, Clip);
	}
}

EBSCreatureAnim UBSCreatureAnimInstance::Choose(const ABSCreatureCharacter& Creature, float Speed) const
{
	EBSCreatureAnim Wanted = Creature.GetAnimOverride();
	if (Wanted == EBSCreatureAnim::Auto)
	{
		const EBSCreatureState State = Creature.GetState();
		if (State == EBSCreatureState::Attack)
		{
			Wanted = EBSCreatureAnim::Attack;
		}
		else if (Speed > 260.f)
		{
			Wanted = EBSCreatureAnim::Run;
		}
		else if (Speed > 12.f)
		{
			Wanted = State == EBSCreatureState::Retreat ? EBSCreatureAnim::Retreat : EBSCreatureAnim::Walk;
		}
		else if (State == EBSCreatureState::Search || State == EBSCreatureState::Investigate)
		{
			Wanted = EBSCreatureAnim::Search;
		}
		else if (State == EBSCreatureState::Observe || State == EBSCreatureState::Stalk)
		{
			Wanted = EBSCreatureAnim::Observe;
		}
		else
		{
			Wanted = EBSCreatureAnim::Idle;
		}
	}
	if (Clips.Contains(Wanted))
	{
		return Wanted;
	}
	// Missing clip: the nearest relative.
	if (IsLocomotion(Wanted) && Clips.Contains(EBSCreatureAnim::Walk))
	{
		return EBSCreatureAnim::Walk;
	}
	return Clips.Contains(EBSCreatureAnim::Idle) ? EBSCreatureAnim::Idle : EBSCreatureAnim::Auto;
}

void UBSCreatureAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	const ABSCreatureCharacter* Creature = Cast<ABSCreatureCharacter>(TryGetPawnOwner());
	if (!Creature)
	{
		return;
	}
	const float Speed = static_cast<float>(Creature->GetVelocity().Size2D());

	const EBSCreatureAnim Next = Choose(*Creature, Speed);
	if (Next != Current)
	{
		Fade = Next == EBSCreatureAnim::Attack ? 0.12f : (Next == EBSCreatureAnim::Run ? 0.2f : 0.35f);
		Current = Next;
		++Serial;
	}

	switch (Current)
	{
	case EBSCreatureAnim::Walk:
	case EBSCreatureAnim::Retreat:
		Rate = FMath::Clamp(Speed / FMath::Max(1.f, WalkClipSpeed), 0.4f, 2.1f);
		break;
	case EBSCreatureAnim::Run:
		Rate = FMath::Clamp(Speed / FMath::Max(1.f, RunClipSpeed), 0.6f, 1.4f);
		break;
	default:
		Rate = 1.f;
		break;
	}

	FVector Target;
	HeadAngles = FVector2D::ZeroVector;
	if (Creature->GetHeadLook(Target) && Current != EBSCreatureAnim::Attack && Current != EBSCreatureAnim::InspectLocker)
	{
		const FVector HeadLocation = Creature->GetFeetLocation() + FVector(0.0, 0.0, 190.0);
		const FVector Local = Creature->GetActorTransform().InverseTransformVectorNoScale(Target - HeadLocation);
		const FRotator Look = Local.Rotation();
		HeadAngles.X = FMath::Clamp(FRotator::NormalizeAxis(Look.Yaw), -70.0, 70.0);
		HeadAngles.Y = FMath::Clamp(FRotator::NormalizeAxis(Look.Pitch), -25.0, 30.0);
	}
}

#include "AI/BSCreatureAnimInstance.h"

#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/Skeleton.h"
#include "AnimationRuntime.h"
#include "BoneContainer.h"
#include "BonePose.h"
#include "Core/BSAnimClips.h"

DEFINE_LOG_CATEGORY_STATIC(LogBSCreatureAnim, Log, All);

namespace
{
	/** V05 clip, the clip of the first version when that one is missing, and the relative that stands in when both are. */
	struct FBSClipInfo
	{
		EBSCreatureAnim Anim;
		const TCHAR* Name;
		const TCHAR* OldName;
		EBSCreatureAnim Relative;
		bool bLoop;
		/** Ground speed the clip was authored for, cm/s; 0 = stands. Keep equal to "speed" in Tools/Blender/anim/clips.py. */
		float Speed;
		/** Turns the head by itself: no look-at on top. */
		bool bOwnHead;
		/** Pairs of steps in one round of a gait, for fades on the same foot. */
		float StepPairs = 1.f;
	};

	const FBSClipInfo GClips[] =
	{
		{ EBSCreatureAnim::Idle, TEXT("Idle_Normal"), TEXT("Idle"), EBSCreatureAnim::Auto, true, 0.f, false },
		{ EBSCreatureAnim::IdleBreathing, TEXT("Idle_Breathing"), nullptr, EBSCreatureAnim::Idle, true, 0.f, false },
		{ EBSCreatureAnim::IdleTwitch, TEXT("Idle_Twitch"), nullptr, EBSCreatureAnim::Idle, true, 0.f, false },
		{ EBSCreatureAnim::Observe, TEXT("Idle_HeadTilt"), TEXT("Observe"), EBSCreatureAnim::Idle, true, 0.f, false },
		{ EBSCreatureAnim::Search, TEXT("Search"), nullptr, EBSCreatureAnim::IdleBreathing, true, 0.f, true },
		{ EBSCreatureAnim::Walk, TEXT("Walk_Slow"), TEXT("Walk"), EBSCreatureAnim::Idle, true, 105.f, false, 2.f },
		{ EBSCreatureAnim::WalkStalk, TEXT("Walk_Stalk"), nullptr, EBSCreatureAnim::Walk, true, 62.f, false, 2.f },
		{ EBSCreatureAnim::WalkInvestigate, TEXT("Walk_Investigate"), nullptr, EBSCreatureAnim::Walk, true, 80.f, true, 3.f },
		{ EBSCreatureAnim::Run, TEXT("Run_Chase"), TEXT("Run"), EBSCreatureAnim::Walk, true, 385.f, false, 2.f },
		{ EBSCreatureAnim::Retreat, TEXT("Retreat"), nullptr, EBSCreatureAnim::Walk, true, 105.f, true, 2.f },
		{ EBSCreatureAnim::Crawl, TEXT("Crawl"), nullptr, EBSCreatureAnim::Walk, true, 60.f, true },
		{ EBSCreatureAnim::TurnLeft, TEXT("Turn_Left"), nullptr, EBSCreatureAnim::Idle, false, 0.f, true },
		{ EBSCreatureAnim::TurnRight, TEXT("Turn_Right"), nullptr, EBSCreatureAnim::Idle, false, 0.f, true },
		{ EBSCreatureAnim::Turn180, TEXT("Turn_180"), nullptr, EBSCreatureAnim::Idle, false, 0.f, true },
		{ EBSCreatureAnim::LookUp, TEXT("Look_Up"), nullptr, EBSCreatureAnim::Search, false, 0.f, true },
		{ EBSCreatureAnim::LookDown, TEXT("Look_Down"), nullptr, EBSCreatureAnim::Search, false, 0.f, true },
		{ EBSCreatureAnim::Listen, TEXT("Listen"), nullptr, EBSCreatureAnim::Search, false, 0.f, true },
		{ EBSCreatureAnim::Reach, TEXT("Reach"), nullptr, EBSCreatureAnim::Observe, false, 0.f, false },
		{ EBSCreatureAnim::OpenDoor, TEXT("Open_Door"), nullptr, EBSCreatureAnim::Idle, false, 0.f, true },
		{ EBSCreatureAnim::InspectLocker, TEXT("Inspect_Locker"), TEXT("InspectLocker"), EBSCreatureAnim::Search, false, 0.f, true },
		{ EBSCreatureAnim::SearchUnderBed, TEXT("Search_Under_Bed"), nullptr, EBSCreatureAnim::InspectLocker, false, 0.f, true },
		{ EBSCreatureAnim::Crouch, TEXT("Crouch"), nullptr, EBSCreatureAnim::Idle, false, 0.f, true },
		{ EBSCreatureAnim::StandUp, TEXT("Stand_Up"), nullptr, EBSCreatureAnim::Idle, false, 0.f, true },
		{ EBSCreatureAnim::Attack, TEXT("Attack"), nullptr, EBSCreatureAnim::Observe, false, 0.f, true },
		{ EBSCreatureAnim::Grab, TEXT("Grab"), nullptr, EBSCreatureAnim::Attack, false, 0.f, true },
		{ EBSCreatureAnim::Disappear, TEXT("Disappear"), nullptr, EBSCreatureAnim::Observe, false, 0.f, true }
	};

	/** Null for Auto. */
	const FBSClipInfo* FindInfo(EBSCreatureAnim Anim)
	{
		for (const FBSClipInfo& Info : GClips)
		{
			if (Info.Anim == Anim) { return &Info; }
		}
		return nullptr;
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
	const FBSClipInfo* Info = FindInfo(Source->Current);
	bWantedLoop = !Info || Info->bLoop;
	bWantedLocomotion = Info && Info->Speed > 0.f;
	WantedStepPairs = Info ? Info->StepPairs : 1.f;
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
		Next.StepPairs = WantedStepPairs;
		Next.FadeSeconds = FMath::Max(0.01f, WantedFade);
		Next.Alpha = Layers.IsEmpty() ? 1.f : 0.f;
		// Walk and run stay on the same foot across the fade.
		if (!Layers.IsEmpty() && Layers.Last().bLocomotion && Next.bLocomotion && Layers.Last().Clip->GetPlayLength() > 0.f)
		{
			const FLayer& Last = Layers.Last();
			const double Step = FMath::Frac(Last.Time / Last.Clip->GetPlayLength() * Last.StepPairs);
			Next.Time = Step / Next.StepPairs * WantedClip->GetPlayLength();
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
	BSAnimClips::Sample(*Layer.Clip, Layer.Time, Layer.bLoop, Output);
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
	const auto Load = [this](const TCHAR* Name) -> UAnimSequence*
	{
		return Name ? BSAnimClips::Load(TEXT("/Game/BlindSpot/Characters/Witness"), FString::Printf(TEXT("A_Wit_%s"), Name), CurrentSkeleton) : nullptr;
	};
	FString Missing;
	for (const FBSClipInfo& Info : GClips)
	{
		UAnimSequence* Clip = Load(Info.Name);
		if (!Clip)
		{
			Clip = Load(Info.OldName);
		}
		if (Clip)
		{
			Clips.Add(Info.Anim, Clip);
		}
		else if (Info.Name)
		{
			Missing += FString::Printf(TEXT(" %s"), Info.Name);
		}
	}
	if (!Clips.Contains(EBSCreatureAnim::Idle))
	{
		UE_LOG(LogBSCreatureAnim, Warning, TEXT("The Witness has no idle clip and stands in its reference pose."));
	}
	if (!Missing.IsEmpty())
	{
		UE_LOG(LogBSCreatureAnim, Log, TEXT("Witness clips without a file, replaced by relatives:%s"), *Missing);
	}
}

float UBSCreatureAnimInstance::GetClipSeconds(EBSCreatureAnim Anim) const
{
	const TObjectPtr<UAnimSequence>* Clip = Clips.Find(Anim);
	return Clip && *Clip ? (*Clip)->GetPlayLength() : 0.f;
}

EBSCreatureAnim UBSCreatureAnimInstance::Resolve(EBSCreatureAnim Wanted) const
{
	// Every chain of relatives ends at Idle and then Auto.
	while (Wanted != EBSCreatureAnim::Auto && !Clips.Contains(Wanted))
	{
		const FBSClipInfo* Info = FindInfo(Wanted);
		Wanted = Info ? Info->Relative : EBSCreatureAnim::Auto;
	}
	return Wanted;
}

EBSCreatureAnim UBSCreatureAnimInstance::NextIdle(float DeltaSeconds)
{
	IdleLeft -= DeltaSeconds;
	if (IdleLeft <= 0.f)
	{
		const float Roll = FMath::FRand();
		IdleVariant = Roll < 0.45f ? EBSCreatureAnim::Idle : (Roll < 0.8f ? EBSCreatureAnim::IdleBreathing : EBSCreatureAnim::IdleTwitch);
		// Whole rounds, so that the change comes where the loop closes.
		IdleLeft = FMath::Max(GetClipSeconds(Resolve(IdleVariant)), 2.f) * (IdleVariant == EBSCreatureAnim::IdleTwitch ? 1.f : 2.f);
	}
	return IdleVariant;
}

EBSCreatureAnim UBSCreatureAnimInstance::Choose(const ABSCreatureCharacter& Creature, float Speed) const
{
	if (Creature.GetAnimOverride() != EBSCreatureAnim::Auto)
	{
		return Creature.GetAnimOverride();
	}
	if (Creature.IsActing())
	{
		return Creature.GetAction();
	}
	const EBSCreatureState State = Creature.GetState();
	const bool bMoving = Speed > 12.f;
	if (State == EBSCreatureState::Attack)
	{
		return EBSCreatureAnim::Attack;
	}
	if (Creature.IsLow())
	{
		// Crouch goes from standing to the floor; after the first crawl a halt is a frozen crawl.
		return bMoving || Current == EBSCreatureAnim::Crawl ? EBSCreatureAnim::Crawl : EBSCreatureAnim::Crouch;
	}
	const bool bSearching = State == EBSCreatureState::Search || State == EBSCreatureState::Investigate;
	if (bMoving)
	{
		if (Speed > 260.f) { return EBSCreatureAnim::Run; }
		if (State == EBSCreatureState::Retreat) { return EBSCreatureAnim::Retreat; }
		if (Creature.GetGait() == EBSCreatureGait::Slow) { return EBSCreatureAnim::WalkStalk; }
		return bSearching && Creature.GetGait() == EBSCreatureGait::Walk ? EBSCreatureAnim::WalkInvestigate : EBSCreatureAnim::Walk;
	}
	if (bSearching) { return EBSCreatureAnim::Search; }
	return State == EBSCreatureState::Observe || State == EBSCreatureState::Stalk ? EBSCreatureAnim::Observe : EBSCreatureAnim::Idle;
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

	EBSCreatureAnim Next = Choose(*Creature, Speed);
	if (Next == EBSCreatureAnim::Idle && !Creature->IsPosed())
	{
		Next = NextIdle(DeltaSeconds);
	}
	Next = Resolve(Next);
	const bool bNewAction = Creature->IsActing() && Creature->GetActionSerial() != SeenAction;
	SeenAction = Creature->GetActionSerial();
	if (Next != Current || bNewAction)
	{
		const bool bStrike = Next == EBSCreatureAnim::Attack || Next == EBSCreatureAnim::Grab;
		Fade = bStrike ? 0.12f : (Next == EBSCreatureAnim::Run ? 0.2f : 0.35f);
		Current = Next;
		++Serial;
	}

	const FBSClipInfo* Info = FindInfo(Current);
	Rate = 1.f;
	if (Info && Info->Speed > 0.f)
	{
		const bool bRun = Current == EBSCreatureAnim::Run;
		Rate = FMath::Clamp(Speed / Info->Speed, bRun ? 0.6f : (Current == EBSCreatureAnim::Crawl ? 0.f : 0.4f), bRun ? 1.4f : 2.1f);
	}

	FVector Target;
	HeadAngles = FVector2D::ZeroVector;
	if (Creature->GetHeadLook(Target) && !(Info && Info->bOwnHead))
	{
		const FVector HeadLocation = Creature->GetFeetLocation() + FVector(0.0, 0.0, 190.0);
		const FVector Local = Creature->GetActorTransform().InverseTransformVectorNoScale(Target - HeadLocation);
		const FRotator Look = Local.Rotation();
		HeadAngles.X = FMath::Clamp(FRotator::NormalizeAxis(Look.Yaw), -70.0, 70.0);
		HeadAngles.Y = FMath::Clamp(FRotator::NormalizeAxis(Look.Pitch), -25.0, 30.0);
	}
}

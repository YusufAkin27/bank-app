#include "Player/BSPlayerAnimInstance.h"

#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "BlindSpot.h"
#include "BoneContainer.h"
#include "BonePose.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/BSAnimClips.h"
#include "Core/Logic/LimbSolver.h"
#include "Player/BSFlashlightComponent.h"
#include "Player/BSPlayerCharacter.h"

namespace
{
	/** Which arms a clip moves. */
	enum EBSArms : uint8 { BSArmLeft = 1, BSArmRight = 2, BSArmBoth = 3 };

	struct FBSArmClip
	{
		EBSPlayerAnim Anim;
		const TCHAR* Name;
		uint8 Arms;
		/** The torch goes where the clip takes it. In all other clips the hand stays on the beam while the torch is held. */
		bool bMovesTorch;
	};

	const FBSArmClip GBSArmClips[] =
	{
		{ EBSPlayerAnim::Idle, TEXT("Idle"), BSArmBoth, false },
		{ EBSPlayerAnim::Walk, TEXT("Walk"), BSArmBoth, false },
		{ EBSPlayerAnim::Run, TEXT("Run"), BSArmBoth, false },
		{ EBSPlayerAnim::FlashlightHold, TEXT("Flashlight_Hold"), BSArmRight, false },
		{ EBSPlayerAnim::FlashlightToggle, TEXT("Flashlight_Toggle"), BSArmRight, false },
		{ EBSPlayerAnim::BatteryChange, TEXT("Battery_Change"), BSArmBoth, true },
		{ EBSPlayerAnim::DoorGrip, TEXT("Door_Grip"), BSArmLeft, false },
		{ EBSPlayerAnim::DoorPush, TEXT("Door_Push"), BSArmLeft, false },
		{ EBSPlayerAnim::DrawerOpen, TEXT("Drawer_Open"), BSArmLeft, false },
		{ EBSPlayerAnim::KeyUse, TEXT("Key_Use"), BSArmLeft, false },
		{ EBSPlayerAnim::Pickup, TEXT("Pickup"), BSArmLeft, false },
		{ EBSPlayerAnim::PhotoInspect, TEXT("Photo_Inspect"), BSArmBoth, false },
		{ EBSPlayerAnim::DocumentRead, TEXT("Document_Read"), BSArmBoth, false },
		{ EBSPlayerAnim::LockerHide, TEXT("Locker_Hide"), BSArmBoth, true },
		{ EBSPlayerAnim::Recoil, TEXT("Recoil"), BSArmBoth, false }
	};

	const FBSArmClip* BSFindArmClip(EBSPlayerAnim Anim)
	{
		for (const FBSArmClip& Entry : GBSArmClips)
		{
			if (Entry.Anim == Anim) { return &Entry; }
		}
		return nullptr;
	}

	constexpr float GBSActionFade = 0.18f;

	/** Takes over the arms of a clip, from the collar bones to the finger tips. */
	void BSBlendArms(FCompactPose& Pose, const FCompactPose& Clip, uint8 Arms, float Alpha)
	{
		const FBoneContainer& Bones = Pose.GetBoneContainer();
		const int32 LeftRoot = Bones.GetPoseBoneIndexForBoneName(TEXT("clavicle_l"));
		const int32 RightRoot = Bones.GetPoseBoneIndexForBoneName(TEXT("clavicle_r"));
		TArray<uint8, TInlineAllocator<160>> SideOf;
		SideOf.SetNumZeroed(Pose.GetNumBones());
		// Parents come before their children.
		for (const FCompactPoseBoneIndex Bone : Pose.ForEachBoneIndex())
		{
			const int32 MeshIndex = Bones.MakeMeshPoseIndex(Bone).GetInt();
			const FCompactPoseBoneIndex Parent = Bones.GetParentBoneIndex(Bone);
			uint8& Side = SideOf[Bone.GetInt()];
			Side = MeshIndex == LeftRoot ? BSArmLeft : (MeshIndex == RightRoot ? BSArmRight : (Parent.IsValid() ? SideOf[Parent.GetInt()] : 0));
			if (Side & Arms)
			{
				const FTransform Before = Pose[Bone];
				Pose[Bone].Blend(Before, Clip[Bone], Alpha);
			}
		}
	}

	BSLogic::Vec3 BSToLogic(const FVector& V) { return { V.X, V.Y, V.Z }; }
	FVector BSFromLogic(const BSLogic::Vec3& V) { return FVector(V.X, V.Y, V.Z); }

	/** Edits a local-space pose through component-space goals. In component space the character faces +Y and his left is +X. */
	class FBSPoseEditor
	{
	public:
		explicit FBSPoseEditor(FCompactPose& InPose) : Pose(InPose), Bones(InPose.GetBoneContainer()) {}

		FCompactPoseBoneIndex Find(FName Name) const
		{
			const int32 MeshIndex = Bones.GetPoseBoneIndexForBoneName(Name);
			return MeshIndex == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIndex));
		}

		FTransform Component(FCompactPoseBoneIndex Bone) const
		{
			FTransform Result = Pose[Bone];
			for (FCompactPoseBoneIndex Parent = Bones.GetParentBoneIndex(Bone); Parent.IsValid(); Parent = Bones.GetParentBoneIndex(Parent))
			{
				Result *= Pose[Parent];
			}
			return Result;
		}

		FVector Location(FCompactPoseBoneIndex Bone) const { return Component(Bone).GetLocation(); }

		void SetRotation(FCompactPoseBoneIndex Bone, const FQuat& ComponentRotation)
		{
			const FCompactPoseBoneIndex Parent = Bones.GetParentBoneIndex(Bone);
			const FQuat ParentRotation = Parent.IsValid() ? Component(Parent).GetRotation() : FQuat::Identity;
			Pose[Bone].SetRotation((ParentRotation.Inverse() * ComponentRotation).GetNormalized());
		}

		void Turn(FCompactPoseBoneIndex Bone, const FQuat& ComponentTurn)
		{
			SetRotation(Bone, ComponentTurn * Component(Bone).GetRotation());
		}

		void Turn(FName Name, const FVector& Axis, float Degrees)
		{
			const FCompactPoseBoneIndex Bone = Find(Name);
			if (Bone.IsValid() && !FMath::IsNearlyZero(Degrees)) { Turn(Bone, FQuat(Axis, FMath::DegreesToRadians(Degrees))); }
		}

		/** Rotates Bone so that Child ends up in the given direction. */
		void Aim(FCompactPoseBoneIndex Bone, FCompactPoseBoneIndex Child, const FVector& Direction)
		{
			const FVector Current = Location(Child) - Location(Bone);
			if (!Current.IsNearlyZero() && !Direction.IsNearlyZero()) { Turn(Bone, FQuat::FindBetweenVectors(Current, Direction)); }
		}

		/** Two-bone IK blended by Alpha in goal space. False when the skeleton lacks the limb. */
		bool SolveLimb(FName UpperName, FName LowerName, FName EndName, const FVector& Goal, const FVector& Pole, float Alpha = 1.f)
		{
			const FCompactPoseBoneIndex Upper = Find(UpperName);
			const FCompactPoseBoneIndex Lower = Find(LowerName);
			const FCompactPoseBoneIndex End = Find(EndName);
			if (!Upper.IsValid() || !Lower.IsValid() || !End.IsValid()) { return false; }

			const FVector Root = Location(Upper);
			const FVector Joint = Location(Lower);
			const FVector Tip = Location(End);
			const BSLogic::LimbSolution Solution = BSLogic::LimbSolver::Solve(BSToLogic(Root), BSToLogic(FMath::Lerp(Tip, Goal, Alpha)),
				(Joint - Root).Size(), (Tip - Joint).Size(), BSToLogic(Pole));
			Aim(Upper, Lower, BSFromLogic(Solution.Joint) - Root);
			Aim(Lower, End, BSFromLogic(Solution.End) - Location(Lower));
			return true;
		}

		FCompactPose& Pose;
		const FBoneContainer& Bones;
	};

	const FVector GBSLeft(1.0, 0.0, 0.0);
	const FVector GBSForward(0.0, 1.0, 0.0);
	const FVector GBSUp(0.0, 0.0, 1.0);

	void BSPoseLeg(FBSPoseEditor& Editor, bool bLeft, const FBSPlayerAnimState& State, const FVector& MoveDirection, const FVector& RefFoot, const FQuat& RefFootRotation)
	{
		const FName Thigh = bLeft ? TEXT("thigh_l") : TEXT("thigh_r");
		const FName Calf = bLeft ? TEXT("calf_l") : TEXT("calf_r");
		const FName Foot = bLeft ? TEXT("foot_l") : TEXT("foot_r");
		const FCompactPoseBoneIndex FootBone = Editor.Find(Foot);
		if (!FootBone.IsValid()) { return; }

		FVector Goal = RefFoot;
		float ToeDown = 0.f;
		if (State.bSeated)
		{
			const FCompactPoseBoneIndex ThighBone = Editor.Find(Thigh);
			if (!ThighBone.IsValid()) { return; }
			Goal = Editor.Location(ThighBone) + GBSForward * 52.0 - GBSUp * 38.0;
		}
		else
		{
			const BSLogic::FootOffset Path = BSLogic::LimbSolver::FootPath(State.LeftFootCycle + (bLeft ? 0.f : 0.5f), State.RunAlpha);
			const float HalfStride = FMath::Min(BSLogic::LimbSolver::HalfStride(State.StepLength, State.RunAlpha), 46.f);
			const float LiftHeight = FMath::Lerp(11.f, 26.f, State.RunAlpha) * (1.f - 0.4f * State.CrouchAlpha);
			Goal += (MoveDirection * (Path.Along * HalfStride) + GBSUp * (Path.Lift * LiftHeight)) * State.StrideWeight;
			ToeDown = 24.f * Path.Lift * State.StrideWeight;
			// A crouched stance is wider and staggered.
			Goal += (GBSLeft * (bLeft ? 5.0 : -5.0) + GBSForward * (bLeft ? 12.0 : -10.0) * (1.f - State.StrideWeight)) * State.CrouchAlpha;
		}
		if (Editor.SolveLimb(Thigh, Calf, Foot, Goal, GBSForward + GBSLeft * (bLeft ? 0.12 : -0.12)))
		{
			// The sole stays parallel to the floor whatever the shin does.
			Editor.SetRotation(FootBone, FQuat(GBSLeft, FMath::DegreesToRadians(-ToeDown)) * RefFootRotation);
		}
	}

	void BSCurlFingers(FBSPoseEditor& Editor, float Alpha)
	{
		const FCompactPoseBoneIndex Index = Editor.Find(TEXT("index_01_r"));
		const FCompactPoseBoneIndex Pinky = Editor.Find(TEXT("pinky_01_r"));
		const FCompactPoseBoneIndex Middle = Editor.Find(TEXT("middle_01_r"));
		const FCompactPoseBoneIndex Hand = Editor.Find(TEXT("hand_r"));
		const FCompactPoseBoneIndex Thumb = Editor.Find(TEXT("thumb_02_r"));
		if (!Index.IsValid() || !Pinky.IsValid() || !Middle.IsValid() || !Hand.IsValid() || !Thumb.IsValid()) { return; }

		const FVector HandLocation = Editor.Location(Hand);
		const FVector Along = (Editor.Location(Middle) - HandLocation).GetSafeNormal();
		const FVector Across = (Editor.Location(Pinky) - Editor.Location(Index)).GetSafeNormal();
		// The thumb always sits on the palm side; it decides which way the fingers close.
		const FVector Axis = FVector::CrossProduct(Along, Across).GetSafeNormal();
		const float PalmSide = FVector::DotProduct(Editor.Location(Thumb) - HandLocation, Axis) >= 0.0 ? 1.f : -1.f;
		const FVector CurlAxis = FVector::CrossProduct(Along, Axis * PalmSide).GetSafeNormal();

		static const FName Fingers[4][3] = {
			{ TEXT("index_01_r"), TEXT("index_02_r"), TEXT("index_03_r") },
			{ TEXT("middle_01_r"), TEXT("middle_02_r"), TEXT("middle_03_r") },
			{ TEXT("ring_01_r"), TEXT("ring_02_r"), TEXT("ring_03_r") },
			{ TEXT("pinky_01_r"), TEXT("pinky_02_r"), TEXT("pinky_03_r") }
		};
		constexpr float Curl[3] = { 48.f, 62.f, 36.f };
		for (const auto& Finger : Fingers)
		{
			for (int32 Joint = 0; Joint < 3; ++Joint) { Editor.Turn(Finger[Joint], CurlAxis, Curl[Joint] * Alpha); }
		}
	}

	/** Moves the hand of the hold clip so that the torch in prop_r lies on the beam. */
	void BSHoldTorch(FBSPoseEditor& Editor, const FTransform& Grip, const FTransform& TorchInProp, float Alpha)
	{
		const FCompactPoseBoneIndex Upper = Editor.Find(TEXT("upperarm_r"));
		const FCompactPoseBoneIndex Lower = Editor.Find(TEXT("lowerarm_r"));
		const FCompactPoseBoneIndex Hand = Editor.Find(TEXT("hand_r"));
		const FCompactPoseBoneIndex Prop = Editor.Find(TEXT("prop_r"));
		if (!Upper.IsValid() || !Lower.IsValid() || !Hand.IsValid() || !Prop.IsValid()) { return; }

		const FTransform HandNow = Editor.Component(Hand);
		const FTransform PropInHand = Editor.Component(Prop).GetRelativeTransform(HandNow);
		FTransform Goal = PropInHand.Inverse() * (TorchInProp.Inverse() * Grip);
		// The elbow keeps to the side where the clip has it.
		const FVector Pole = Editor.Location(Lower) - (Editor.Location(Upper) + HandNow.GetLocation()) * 0.5;
		Editor.SolveLimb(TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r"), Goal.GetLocation(), Pole, Alpha);
		Editor.SetRotation(Hand, FQuat::Slerp(HandNow.GetRotation(), Goal.GetRotation(), Alpha));
	}

	void BSPoseRightHand(FBSPoseEditor& Editor, const FTransform& Grip, float Alpha)
	{
		const FCompactPoseBoneIndex Hand = Editor.Find(TEXT("hand_r"));
		const FCompactPoseBoneIndex Middle = Editor.Find(TEXT("middle_01_r"));
		const FCompactPoseBoneIndex Index = Editor.Find(TEXT("index_01_r"));
		const FCompactPoseBoneIndex Pinky = Editor.Find(TEXT("pinky_01_r"));
		if (!Hand.IsValid() || !Middle.IsValid() || !Index.IsValid() || !Pinky.IsValid()) { return; }

		const FVector Along = Editor.Location(Middle) - Editor.Location(Hand);
		const FVector Across = Editor.Location(Pinky) - Editor.Location(Index);
		const FVector Beam = Grip.GetRotation().GetForwardVector();
		const FVector GripRight = Grip.GetRotation().GetRightVector();
		// Underhand hold: the barrel lies across the upturned palm, index finger nearest the lens.
		const FVector WantedAlong = (Beam * 0.51 - GripRight * 0.82 - Grip.GetRotation().GetUpVector() * 0.26).GetSafeNormal();
		const FQuat From = FRotationMatrix::MakeFromXY(Along, Across).ToQuat();
		const FQuat To = FRotationMatrix::MakeFromXY(WantedAlong, -Beam).ToQuat();
		const FQuat Full = To * From.Inverse();
		Editor.Turn(Hand, FQuat::Slerp(FQuat::Identity, Full, Alpha));
		BSCurlFingers(Editor, Alpha);
	}
}

void FBSPlayerAnimProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
	UBSPlayerAnimInstance* Source = CastChecked<UBSPlayerAnimInstance>(InAnimInstance);
	Source->GatherState();
	State = Source->State;
	const USkeletalMeshComponent* Mesh = InAnimInstance->GetSkelMeshComponent();
	ComponentToWorld = Mesh ? Mesh->GetComponentTransform() : FTransform::Identity;
	for (const TPair<EBSPlayerAnim, TObjectPtr<UAnimSequence>>& Pair : Source->Clips) { Clips[static_cast<int32>(Pair.Key)] = Pair.Value; }
}

void FBSPlayerAnimProxy::Update(float DeltaSeconds)
{
	LoopTime += DeltaSeconds;
	if (State.ActionSerial != SeenSerial)
	{
		SeenSerial = State.ActionSerial;
		if (const UAnimSequence* Clip = FindClip(State.Action))
		{
			if (Layers.Num() >= 3) { Layers.RemoveAt(0); }
			FLayer Next;
			Next.Anim = State.Action;
			Next.Clip = Clip;
			Next.Serial = SeenSerial;
			Layers.Add(Next);
		}
	}
	for (int32 Index = Layers.Num() - 1; Index >= 0; --Index)
	{
		FLayer& Layer = Layers[Index];
		const bool bOn = Layer.Serial == State.ActionSerial && State.Action == Layer.Anim;
		Layer.Time = FMath::Min(Layer.Time + DeltaSeconds, Layer.Clip->GetPlayLength());
		Layer.Alpha = FMath::FInterpConstantTo(Layer.Alpha, bOn ? 1.f : 0.f, DeltaSeconds, 1.f / GBSActionFade);
		if (!bOn && Layer.Alpha <= 0.f) { Layers.RemoveAt(Index); }
	}
}

bool FBSPlayerAnimProxy::GetTorchInProp(FTransform& OutTransform) const
{
	OutTransform = TorchInProp;
	return bTorchKnown;
}

bool FBSPlayerAnimProxy::Evaluate(FPoseContext& Output)
{
	// VERIFY-UE58: native evaluation without a root node; an AnimBlueprint child class evaluates its own graph instead.
	if (HasRootNode()) { return false; }

	Output.ResetToRefPose();
	FBSPoseEditor Editor(Output.Pose);

	const FCompactPoseBoneIndex FootL = Editor.Find(TEXT("foot_l"));
	const FCompactPoseBoneIndex FootR = Editor.Find(TEXT("foot_r"));
	const FTransform RefFootL = FootL.IsValid() ? Editor.Component(FootL) : FTransform::Identity;
	const FTransform RefFootR = FootR.IsValid() ? Editor.Component(FootR) : FTransform::Identity;
	const FVector MoveDirection = ComponentToWorld.InverseTransformVectorNoScale(State.MoveDirection).GetSafeNormal2D();

	const float Swing = FMath::Sin(2.f * UE_PI * State.LeftFootCycle) * State.StrideWeight;
	const FCompactPoseBoneIndex Pelvis = Editor.Find(TEXT("pelvis"));
	if (Pelvis.IsValid() && !State.bSeated)
	{
		// Lowest at touch-down, plus enough bend that the front leg reaches the floor.
		const float Dip = (1.5f + 2.5f * State.RunAlpha) * (1.f + FMath::Cos(4.f * UE_PI * State.LeftFootCycle)) * State.StrideWeight;
		FTransform PelvisTransform = Editor.Component(Pelvis);
		PelvisTransform.AddToTranslation(-GBSUp * (40.f * State.CrouchAlpha + Dip + 2.5f) + GBSLeft * (14.f * State.LeanAlpha));
		const FCompactPoseBoneIndex Parent = Editor.Bones.GetParentBoneIndex(Pelvis);
		Output.Pose[Pelvis] = Parent.IsValid() ? PelvisTransform.GetRelativeTransform(Editor.Component(Parent)) : PelvisTransform;
	}

	// A positive turn around his left (+X) tips the body backwards, so forward bends are negative.
	const float Bend = 26.f * State.CrouchAlpha + 9.f * State.RunAlpha * State.StrideWeight + 6.f * State.BagAlpha
		+ FMath::Clamp(-State.ViewPitch, 0.f, 70.f) * 0.12f + (State.bSeated ? -8.f : 0.f);
	static const FName Spine[3] = { TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03") };
	for (const FName Bone : Spine)
	{
		Editor.Turn(Bone, GBSLeft, -Bend / 3.f);
		Editor.Turn(Bone, GBSForward, 6.f * State.LeanAlpha);
		Editor.Turn(Bone, GBSUp, 2.5f * Swing);
	}
	Editor.Turn(TEXT("neck_01"), GBSLeft, Bend * 0.5f + State.ViewPitch * 0.4f);
	Editor.Turn(TEXT("head"), GBSLeft, Bend * 0.3f + State.ViewPitch * 0.35f);

	BSPoseLeg(Editor, true, State, MoveDirection, RefFootL.GetLocation(), RefFootL.GetRotation());
	BSPoseLeg(Editor, false, State, MoveDirection, RefFootR.GetLocation(), RefFootR.GetRotation());

	// Free arms hang beside the hips and swing against the legs.
	for (const bool bLeft : { true, false })
	{
		const FName Upper = bLeft ? TEXT("upperarm_l") : TEXT("upperarm_r");
		const FName Lower = bLeft ? TEXT("lowerarm_l") : TEXT("lowerarm_r");
		const FName Hand = bLeft ? TEXT("hand_l") : TEXT("hand_r");
		const FCompactPoseBoneIndex UpperBone = Editor.Find(Upper);
		if (!UpperBone.IsValid()) { continue; }
		const double Side = bLeft ? 1.0 : -1.0;
		const FVector Shoulder = Editor.Location(UpperBone);
		const float ArmSwing = (bLeft ? -Swing : Swing) * FMath::Lerp(11.f, 26.f, State.RunAlpha);
		FVector Rest = Shoulder + GBSLeft * (Side * 7.0) - GBSUp * FMath::Lerp(50.f, 26.f, State.RunAlpha * State.StrideWeight)
			+ GBSForward * (6.f + 16.f * State.RunAlpha * State.StrideWeight + ArmSwing);
		if (State.bSeated) { Rest = Shoulder + GBSLeft * (Side * -2.0) + GBSForward * 34.0 - GBSUp * 38.0; }
		const FVector ElbowPole = -GBSForward + GBSLeft * (Side * 0.25) - GBSUp * 0.2;
		Editor.SolveLimb(Upper, Lower, Hand, Rest, ElbowPole);
	}

	// Arms of the clips that exist.
	const auto Overlay = [&Output](const UAnimSequence* Clip, float Time, bool bLoop, uint8 Arms, float Alpha)
	{
		if (!Clip || Alpha <= 0.001f) { return; }
		FPoseContext ClipPose(Output);
		BSAnimClips::Sample(*Clip, Time, bLoop, ClipPose);
		BSBlendArms(Output.Pose, ClipPose.Pose, Arms, Alpha);
	};
	const auto Looped = [this, &Overlay](EBSPlayerAnim Anim, float Phase, uint8 Arms, float Alpha)
	{
		const UAnimSequence* Clip = FindClip(Anim);
		const float Length = Clip ? Clip->GetPlayLength() : 0.f;
		// A negative phase means: runs by itself.
		Overlay(Clip, Phase < 0.f ? (Length > 0.f ? FMath::Fmod(LoopTime, Length) : 0.f) : Phase * Length, true, Arms, Alpha);
	};
	if (!State.bSeated && !State.bDead)
	{
		const float Phase = FMath::Frac(State.LeftFootCycle);
		// Without a walk clip the coded swing stays visible.
		Looped(EBSPlayerAnim::Idle, -1.f, BSArmBoth, FindClip(EBSPlayerAnim::Walk) ? 1.f : 1.f - State.StrideWeight);
		Looped(EBSPlayerAnim::Walk, Phase, BSArmBoth, State.StrideWeight);
		Looped(EBSPlayerAnim::Run, Phase, BSArmBoth, State.StrideWeight * State.RunAlpha);
	}
	const UAnimSequence* Hold = FindClip(EBSPlayerAnim::FlashlightHold);
	if (Hold && !bTorchKnown)
	{
		// In the first frame of the hold clip the torch points straight ahead; that gives its place in the bone, whatever the axes of the bone are.
		FPoseContext First(Output);
		BSAnimClips::Sample(*Hold, 0.0, true, First);
		const FBSPoseEditor FirstEditor(First.Pose);
		const FCompactPoseBoneIndex Prop = FirstEditor.Find(TEXT("prop_r"));
		if (Prop.IsValid())
		{
			TorchInProp = FTransform(FirstEditor.Component(Prop).GetRotation().Inverse() * FRotationMatrix::MakeFromXZ(GBSForward, GBSUp).ToQuat());
			bTorchKnown = true;
		}
	}
	const bool bHoldClip = Hold && bTorchKnown;
	if (bHoldClip) { Looped(EBSPlayerAnim::FlashlightHold, -1.f, BSArmRight, State.Hands.RightAlpha); }

	// The left hand reaches down to the messenger bag on the left hip.
	if (State.BagAlpha > 0.01f && Pelvis.IsValid())
	{
		const FVector Bag = Editor.Location(Pelvis) + GBSLeft * 24.0 + GBSForward * 14.0 + GBSUp * 2.0;
		Editor.SolveLimb(TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l"), Bag, -GBSForward + GBSLeft * 0.6, State.BagAlpha);
	}

	float TorchOnBeam = 1.f;
	for (const FLayer& Layer : Layers)
	{
		const FBSArmClip* Info = BSFindArmClip(Layer.Anim);
		const float Alpha = FMath::SmoothStep(0.f, 1.f, Layer.Alpha);
		Overlay(Layer.Clip, Layer.Time, false, Info ? Info->Arms : 0, Alpha);
		if (Info && Info->bMovesTorch) { TorchOnBeam *= 1.f - Alpha; }
	}

	if (!State.bDead)
	{
		if (State.Hands.LeftAlpha > 0.01f)
		{
			const FTransform Target = State.Hands.LeftTarget.GetRelativeTransform(ComponentToWorld);
			Editor.SolveLimb(TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l"), Target.GetLocation(), -GBSUp + GBSLeft * 0.6 - GBSForward * 0.3, State.Hands.LeftAlpha);
		}
		const float RightAlpha = State.Hands.RightAlpha * (bHoldClip ? TorchOnBeam : 1.f);
		if (RightAlpha > 0.01f && bHoldClip)
		{
			BSHoldTorch(Editor, State.Hands.RightTarget.GetRelativeTransform(ComponentToWorld), TorchInProp, RightAlpha);
		}
		else if (RightAlpha > 0.01f)
		{
			const FTransform Grip = State.Hands.RightTarget.GetRelativeTransform(ComponentToWorld);
			// One palm length back along the hand direction used in BSPoseRightHand.
			const FVector Wrist = Grip.GetLocation() + Grip.GetRotation().RotateVector(FVector(-4.5, 7.2, -1.0));
			Editor.SolveLimb(TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r"), Wrist, -GBSUp - GBSLeft * 0.55 - GBSForward * 0.25, RightAlpha);
			BSPoseRightHand(Editor, Grip, RightAlpha);
		}
	}

	Output.Pose.NormalizeRotations();
	return true;
}

FAnimInstanceProxy* UBSPlayerAnimInstance::CreateAnimInstanceProxy()
{
	return new FBSPlayerAnimProxy(this);
}

void UBSPlayerAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();
	RootMotionMode = ERootMotionMode::IgnoreRootMotion;
	if (!Clips.IsEmpty() || !CurrentSkeleton) { return; }
	FString Missing;
	for (const FBSArmClip& Entry : GBSArmClips)
	{
		if (UAnimSequence* Clip = BSAnimClips::Load(TEXT("/Game/BlindSpot/Characters/Player"), FString::Printf(TEXT("A_Ply_%s"), Entry.Name), CurrentSkeleton))
		{
			Clips.Add(Entry.Anim, Clip);
		}
		else
		{
			Missing += FString::Printf(TEXT(" %s"), Entry.Name);
		}
	}
	if (!Missing.IsEmpty()) { UE_LOG(LogBlindSpot, Log, TEXT("Arm clips without a file, posed by code:%s"), *Missing); }
}

float UBSPlayerAnimInstance::GetClipSeconds(EBSPlayerAnim Anim) const
{
	const TObjectPtr<UAnimSequence>* Clip = Clips.Find(Anim);
	return Clip && *Clip ? (*Clip)->GetPlayLength() : 0.f;
}

void UBSPlayerAnimInstance::NativePostEvaluateAnimation()
{
	Super::NativePostEvaluateAnimation();
	FTransform TorchInProp;
	const ABSPlayerCharacter* Player = bTorchPlaced ? nullptr : Cast<ABSPlayerCharacter>(TryGetPawnOwner());
	if (Player && GetSkelMeshComponent() == Player->GetArmsMesh() && GetProxyOnGameThread<FBSPlayerAnimProxy>().GetTorchInProp(TorchInProp))
	{
		bTorchPlaced = true;
		Player->GetFlashlight()->HoldInHand(Player->GetArmsMesh(), TEXT("prop_r"), TorchInProp);
	}
}

void UBSPlayerAnimInstance::GatherState()
{
	const ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(TryGetPawnOwner());
	if (!Player) { return; }
	State = Player->MakeAnimState();
	if (GetSkelMeshComponent() == Player->GetArmsMesh())
	{
		// The camera already carries lean, crouch and pitch; bending the hidden spine again would move the shoulders twice.
		State.ViewPitch = 0.f;
		State.CrouchAlpha = 0.f;
		State.LeanAlpha = 0.f;
		State.StrideWeight *= 0.3f;
		State.RunAlpha *= 0.3f;
	}
}

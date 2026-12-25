#include "Interaction/BSInteractionComponent.h"

#include "Camera/CameraComponent.h"
#include "CollisionQueryParams.h"
#include "Components/PrimitiveComponent.h"
#include "Core/BSInterfaces.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Interaction/BSHidingSpot.h"
#include "Interaction/BSPhysicsProp.h"
#include "Interaction/BSWorldHelpers.h"
#include "PhysicsEngine/PhysicsHandleComponent.h"
#include "Player/BSPlayerCharacter.h"
#include "UI/BSLocalization.h"
#include "UI/BSUISubsystem.h"

namespace BSInteractionTuning
{
	constexpr float IdleInterval = 1.f / 30.f;
	constexpr float SwitchDelay = 0.06f;
	constexpr float StickinessDegrees = 3.f;
	constexpr float CarryBreakDistance = 130.f;
	constexpr float ThrowChargeSeconds = 0.8f;
}

UBSInteractionComponent::UBSInteractionComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
	PrimaryComponentTick.TickInterval = BSInteractionTuning::IdleInterval;
}

void UBSInteractionComponent::BeginPlay()
{
	Super::BeginPlay();
	PhysicsHandle = NewObject<UPhysicsHandleComponent>(GetOwner(), NAME_None, RF_Transient);
	PhysicsHandle->RegisterComponent();
	PhysicsHandle->LinearDamping = 180.f;
	PhysicsHandle->LinearStiffness = 1500.f;
	PhysicsHandle->AngularDamping = 220.f;
	PhysicsHandle->AngularStiffness = 1200.f;
	PhysicsHandle->InterpolationSpeed = 14.f;
}

void UBSInteractionComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	CancelInteraction();
	SetFocus(nullptr, FHitResult());
	Super::EndPlay(EndPlayReason);
}

APawn* UBSInteractionComponent::GetPawn() const
{
	return Cast<APawn>(GetOwner());
}

bool UBSInteractionComponent::GetView(FVector& OutLocation, FVector& OutForward) const
{
	const ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(GetOwner());
	const UCameraComponent* Camera = Player ? Player->GetCamera() : nullptr;
	if (!Camera) { return false; }
	OutLocation = Camera->GetComponentLocation();
	OutForward = Camera->GetForwardVector();
	return true;
}

bool UBSInteractionComponent::IsUsable(const AActor* Actor) const
{
	return IsValid(Actor) && Actor->Implements<UInteractable>() && IInteractable::Execute_CanInteract(Actor, GetPawn());
}

AActor* UBSInteractionComponent::FindTarget(FHitResult& OutHit, bool& bOutDirect) const
{
	bOutDirect = false;
	FVector Start;
	FVector Forward;
	const UWorld* World = GetWorld();
	if (!World || !GetView(Start, Forward)) { return nullptr; }

	const FVector End = Start + Forward * Reach;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(BSInteraction), false, GetOwner());
	if (Carried.IsValid()) { Params.AddIgnoredActor(Carried.Get()); }

	FHitResult Direct;
	if (World->LineTraceSingleByChannel(Direct, Start, End, ECC_Visibility, Params) && IsUsable(Direct.GetActor()))
	{
		OutHit = Direct;
		bOutDirect = true;
		return Direct.GetActor();
	}

	// Object queries report every shape along the way, not only the first blocking one.
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_WorldStatic);
	Objects.AddObjectTypesToQuery(ECC_WorldDynamic);
	Objects.AddObjectTypesToQuery(ECC_PhysicsBody);
	TArray<FHitResult> Hits;
	World->SweepMultiByObjectType(Hits, Start + Forward * AssistRadius, End, FQuat::Identity, Objects, FCollisionShape::MakeSphere(AssistRadius), Params);

	AActor* Best = nullptr;
	float BestScore = TNumericLimits<float>::Max();
	TArray<const AActor*, TInlineAllocator<8>> Seen;
	for (const FHitResult& Hit : Hits)
	{
		AActor* Candidate = Hit.GetActor();
		if (!Candidate || Seen.Contains(Candidate)) { continue; }
		Seen.Add(Candidate);
		if (!IsUsable(Candidate)) { continue; }

		const UPrimitiveComponent* Component = Hit.GetComponent();
		const FVector Point = Hit.bStartPenetrating && Component ? Component->Bounds.Origin : FVector(Hit.ImpactPoint);
		const FVector Offset = Point - Start;
		const double Distance = Offset.Size();
		if (Distance > Reach + AssistRadius) { continue; }

		const double Cosine = Distance > 1.0 ? FVector::DotProduct(Offset / Distance, Forward) : 1.0;
		float Score = static_cast<float>(FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Cosine, -1.0, 1.0))) + Distance * 0.02);
		if (Candidate == Focused.Get()) { Score -= BSInteractionTuning::StickinessDegrees; }
		if (Score >= BestScore) { continue; }

		FHitResult Block;
		const bool bBlocked = World->LineTraceSingleByChannel(Block, Start, Point, ECC_Visibility, Params)
			&& Block.GetActor() != Candidate && Block.Distance < Distance - 3.0;
		if (bBlocked) { continue; }

		Best = Candidate;
		BestScore = Score;
		OutHit = Hit;
		OutHit.ImpactPoint = Point;
	}
	return Best;
}

void UBSInteractionComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (Carried.IsValid()) { UpdateCarry(); }
	if (ActiveType != EBSInteractionType::Press && Active.IsValid()) { UpdateActive(DeltaTime); }
	else { UpdateFocus(DeltaTime); }
	UpdatePrompt();
	RefreshTickRate();
}

void UBSInteractionComponent::UpdateFocus(float DeltaTime)
{
	const UBSUISubsystem* UI = BSWorld::GameSubsystem<UBSUISubsystem>(this);
	if (!bInteractionEnabled || (UI && UI->IsAnyMenuOpen()))
	{
		SetFocus(nullptr, FHitResult());
		return;
	}

	// Inside a hiding spot the spot itself is always the target, wherever the player looks.
	const ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(GetOwner());
	if (Player && Player->IsHidden_BS())
	{
		SetFocus(Player->GetHidingSpot(), FHitResult());
		return;
	}

	FHitResult Hit;
	bool bDirect = false;
	AActor* Best = Carried.IsValid() ? nullptr : FindTarget(Hit, bDirect);
	if (Best == Focused.Get())
	{
		Pending = nullptr;
		PendingTime = 0.f;
		if (Best) { FocusHit = Hit; } else if (Focused.IsStale()) { SetFocus(nullptr, Hit); }
		return;
	}
	if (Best != Pending.Get() || PendingTime <= 0.f)
	{
		Pending = Best;
		PendingTime = 0.f;
	}
	PendingTime += DeltaTime;
	const float Required = Best ? (bDirect ? 0.f : BSInteractionTuning::SwitchDelay) : (IsUsable(Focused.Get()) ? FocusGrace : 0.f);
	if (PendingTime >= Required) { SetFocus(Best, Hit); }
}

void UBSInteractionComponent::SetFocus(AActor* NewFocus, const FHitResult& Hit)
{
	Pending = nullptr;
	PendingTime = 0.f;
	FocusHit = Hit;
	AActor* Old = Focused.Get();
	if (Old == NewFocus && !Focused.IsStale()) { return; }
	if (Old && Old->Implements<UInteractable>()) { IInteractable::Execute_SetFocused(Old, false); }
	Focused = NewFocus;
	if (NewFocus && NewFocus->Implements<UInteractable>()) { IInteractable::Execute_SetFocused(NewFocus, true); }
	OnFocusChanged.Broadcast(NewFocus);
	if (!NewFocus) { HidePrompt(); }
}

void UBSInteractionComponent::UpdatePrompt()
{
	UBSUISubsystem* UI = BSWorld::GameSubsystem<UBSUISubsystem>(this);
	if (!UI) { return; }
	FText Text;
	if (Carried.IsValid()) { Text = BSLoc::Text(TEXT("Prompt_DropThrow")); }
	else if (Focused.IsValid() && !IsDragging()) { Text = IInteractable::Execute_GetInteractionText(Focused.Get(), GetPawn()); }

	if (Text.IsEmpty())
	{
		HidePrompt();
	}
	else if (!bPromptVisible || !ShownPrompt.Equals(Text.ToString()))
	{
		ShownPrompt = Text.ToString();
		bPromptVisible = true;
		UI->ShowPrompt(Text);
	}
}

void UBSInteractionComponent::HidePrompt()
{
	if (!bPromptVisible) { return; }
	bPromptVisible = false;
	ShownPrompt.Reset();
	if (UBSUISubsystem* UI = BSWorld::GameSubsystem<UBSUISubsystem>(this)) { UI->HidePrompt(); }
}

void UBSInteractionComponent::StartInteract()
{
	if (!bInteractionEnabled || Active.IsValid()) { return; }
	if (Carried.IsValid())
	{
		bThrowArmed = true;
		ThrowPressTime = GetWorld()->GetTimeSeconds();
		return;
	}
	AActor* Target = Focused.Get();
	if (!IsUsable(Target)) { return; }

	Active = Target;
	ActiveHit = FocusHit;
	ActiveType = IInteractable::Execute_GetInteractionType(Target);
	PendingLook = FVector2D::ZeroVector;
	HoldTime = 0.f;
	bHoldFired = false;
	if (ActiveType != EBSInteractionType::Hold) { IInteractable::Execute_BeginInteract(Target, GetPawn(), ActiveHit); }
	RefreshTickRate();
}

void UBSInteractionComponent::StopInteract()
{
	if (bThrowArmed)
	{
		bThrowArmed = false;
		const float Held = static_cast<float>(GetWorld()->GetTimeSeconds() - ThrowPressTime);
		if (Held < ThrowHoldSeconds) { DropCarried(); }
		else { ThrowCarried((Held - ThrowHoldSeconds) / BSInteractionTuning::ThrowChargeSeconds); }
	}
	FinishActive();
}

void UBSInteractionComponent::FinishActive()
{
	AActor* Target = Active.Get();
	const bool bBegan = ActiveType != EBSInteractionType::Hold || bHoldFired;
	const bool bWasHold = ActiveType == EBSInteractionType::Hold && HoldTime > 0.f;
	Active = nullptr;
	ActiveType = EBSInteractionType::Press;
	HoldTime = 0.f;
	bHoldFired = false;
	if (Target && bBegan) { IInteractable::Execute_EndInteract(Target, GetPawn()); }
	if (bWasHold)
	{
		if (UBSUISubsystem* UI = BSWorld::GameSubsystem<UBSUISubsystem>(this)) { UI->ShowHoldProgress(0.f); }
	}
	RefreshTickRate();
}

bool UBSInteractionComponent::HandleLookInput(FVector2D LookDelta)
{
	if (!IsDragging()) { return false; }
	PendingLook += LookDelta;
	return true;
}

void UBSInteractionComponent::UpdateActive(float DeltaTime)
{
	AActor* Target = Active.Get();
	FVector ViewLocation;
	FVector ViewForward;
	const UPrimitiveComponent* Component = ActiveHit.GetComponent();
	const bool bTooFar = GetView(ViewLocation, ViewForward) && Component
		&& Component->Bounds.ComputeSquaredDistanceFromBoxToPoint(ViewLocation) > FMath::Square(Reach * 1.25f);
	if (bTooFar || !IsUsable(Target))
	{
		FinishActive();
		return;
	}

	if (ActiveType == EBSInteractionType::Drag)
	{
		const FVector2D Look = PendingLook;
		PendingLook = FVector2D::ZeroVector;
		IInteractable::Execute_DragInteract(Target, GetPawn(), Look, DeltaTime);
		return;
	}

	if (bHoldFired) { return; }
	const float Duration = FMath::Max(IInteractable::Execute_GetHoldDuration(Target), 0.01f);
	HoldTime += DeltaTime;
	if (UBSUISubsystem* UI = BSWorld::GameSubsystem<UBSUISubsystem>(this)) { UI->ShowHoldProgress(FMath::Min(HoldTime / Duration, 1.f)); }
	if (HoldTime >= Duration)
	{
		bHoldFired = true;
		IInteractable::Execute_BeginInteract(Target, GetPawn(), ActiveHit);
		if (UBSUISubsystem* UI = BSWorld::GameSubsystem<UBSUISubsystem>(this)) { UI->ShowHoldProgress(0.f); }
	}
}

void UBSInteractionComponent::CancelInteraction()
{
	bThrowArmed = false;
	FinishActive();
	DropCarried();
}

void UBSInteractionComponent::SetInteractionEnabled(bool bEnable)
{
	if (bInteractionEnabled == bEnable) { return; }
	bInteractionEnabled = bEnable;
	if (!bEnable)
	{
		CancelInteraction();
		SetFocus(nullptr, FHitResult());
	}
}

bool UBSInteractionComponent::GetHandTarget(FTransform& OutTransform) const
{
	const AActor* Target = Active.IsValid() ? Active.Get() : Focused.Get();
	return Target && Target->Implements<UInteractable>() && IInteractable::Execute_GetHandTarget(Target, OutTransform);
}

void UBSInteractionComponent::BeginCarry(ABSPhysicsProp* Prop)
{
	if (!Prop || !PhysicsHandle || Carried.IsValid()) { return; }
	UPrimitiveComponent* Body = Prop->GetBody();
	if (!Body || !Body->IsSimulatingPhysics()) { return; }
	FVector ViewLocation;
	FVector ViewForward;
	if (!GetView(ViewLocation, ViewForward)) { return; }

	Carried = Prop;
	bThrowArmed = false;
	CarryRotationOffset = (Body->GetComponentRotation() - FRotator(0.0, ViewForward.Rotation().Yaw, 0.0)).GetNormalized();
	Prop->NotifyCarried(true, GetPawn());
	PhysicsHandle->GrabComponentAtLocationWithRotation(Body, NAME_None, Body->GetCenterOfMass(), Body->GetComponentRotation());
	RefreshTickRate();
}

void UBSInteractionComponent::UpdateCarry()
{
	FVector ViewLocation;
	FVector ViewForward;
	UPrimitiveComponent* Body = Carried->GetBody();
	if (!Body || !PhysicsHandle || !GetView(ViewLocation, ViewForward))
	{
		DropCarried();
		return;
	}
	const FVector Goal = ViewLocation + ViewForward * (CarryDistance + Body->Bounds.SphereRadius * 0.5) - FVector(0.0, 0.0, 14.0);
	if (FVector::DistSquared(Body->GetCenterOfMass(), Goal) > FMath::Square(BSInteractionTuning::CarryBreakDistance))
	{
		DropCarried();
		return;
	}
	PhysicsHandle->SetTargetLocationAndRotation(Goal, FRotator(0.0, ViewForward.Rotation().Yaw, 0.0) + CarryRotationOffset);
}

void UBSInteractionComponent::DropCarried()
{
	ABSPhysicsProp* Prop = Carried.Get();
	Carried = nullptr;
	bThrowArmed = false;
	if (PhysicsHandle && PhysicsHandle->GetGrabbedComponent()) { PhysicsHandle->ReleaseComponent(); }
	if (Prop) { Prop->NotifyCarried(false, GetPawn()); }
	RefreshTickRate();
}

void UBSInteractionComponent::ThrowCarried(float Charge01)
{
	ABSPhysicsProp* Prop = Carried.Get();
	FVector ViewLocation;
	FVector ViewForward;
	const bool bHasView = GetView(ViewLocation, ViewForward);
	DropCarried();
	if (!Prop || !bHasView) { return; }
	if (UPrimitiveComponent* Body = Prop->GetBody())
	{
		// Heavier props leave the hand slower.
		const float MassFactor = FMath::Clamp(3.f / FMath::Max(Body->GetMass(), 0.1f), 0.25f, 1.f);
		const float ThrowSpeed = FMath::Lerp(420.f, 1150.f, FMath::Clamp(Charge01, 0.f, 1.f)) * FMath::Sqrt(MassFactor);
		Body->SetPhysicsLinearVelocity(ViewForward * ThrowSpeed + FVector(0.0, 0.0, 90.0));
		Body->SetPhysicsAngularVelocityInDegrees(FMath::VRand() * 240.0);
	}
}

void UBSInteractionComponent::RefreshTickRate()
{
	const bool bEveryFrame = Active.IsValid() || Carried.IsValid();
	SetComponentTickInterval(bEveryFrame ? 0.f : BSInteractionTuning::IdleInterval);
}

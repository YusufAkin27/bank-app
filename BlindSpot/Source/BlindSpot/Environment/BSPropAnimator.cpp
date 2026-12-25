#include "Environment/BSPropAnimator.h"

#include "CollisionQueryParams.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/World.h"
#include "Interaction/BSWorldHelpers.h"

ABSPropAnimator::ABSPropAnimator()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	MeshComponent->SetMobility(EComponentMobility::Movable);
	MeshComponent->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
	SetRootComponent(MeshComponent);
}

void ABSPropAnimator::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(MeshComponent, Mesh);
}

void ABSPropAnimator::BeginPlay()
{
	Super::BeginPlay();
	Home = GetActorTransform();
}

float ABSPropAnimator::MeasureFreeWay(const FVector& Direction, float Wanted) const
{
	const FBoxSphereBounds& Bounds = MeshComponent->Bounds;
	// Lifted off the floor and slimmer than the object, so that neither floor nor neighbours touch at the start.
	const FVector Half = (Bounds.BoxExtent * FVector(0.7, 0.7, 0.55)).ComponentMax(FVector(2.0));
	const FVector From = Bounds.Origin + FVector(0.0, 0.0, Bounds.BoxExtent.Z * 0.3);
	const double Margin = FVector::DotProduct(Bounds.BoxExtent - Half, Direction.GetAbs()) + 4.0;
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(BSPropWay), false, this);
	FHitResult Hit;
	if (!GetWorld()->SweepSingleByChannel(Hit, From, From + Direction * (Wanted + Margin), FQuat::Identity, ECC_WorldDynamic, FCollisionShape::MakeBox(Half), Params)) { return Wanted; }
	return FMath::Clamp(Hit.Distance - static_cast<float>(Margin), 0.f, Wanted);
}

void ABSPropAnimator::Play(FName InMotion)
{
	if (IsPlaying()) { return; }
	ActiveName = InMotion.IsNone() ? Motion : InMotion;
	Start = GetActorTransform();
	Elapsed = 0.f;
	Turn = 0.f;
	Travel = FVector::ZeroVector;
	bCreakArmed = true;
	FName Cue;

	if (ActiveName == TEXT("Nudge"))
	{
		Active = EMotion::Nudge;
		Duration = 0.55f;
		Turn = FMath::FRandRange(-9.f, 9.f);
		// Sideways or backwards, whichever leaves more room.
		const FVector Options[] = { GetActorRightVector(), -GetActorRightVector(), -GetActorForwardVector() };
		for (const FVector& Option : Options)
		{
			const float Free = MeasureFreeWay(Option, NudgeDistance);
			if (Free > Travel.Size()) { Travel = Option * Free; }
		}
		Cue = TEXT("Chair_Scrape");
	}
	else if (ActiveName == TEXT("Roll"))
	{
		Active = EMotion::Roll;
		const float Free = MeasureFreeWay(GetActorForwardVector(), RollDistance);
		Travel = GetActorForwardVector() * Free;
		Turn = FMath::FRandRange(-14.f, 14.f) * Free / FMath::Max(RollDistance, 1.f);
		Duration = FMath::Max(1.f, Free / 48.f);
		Cue = TEXT("Wheelchair_Roll");
	}
	else if (ActiveName == TEXT("Rock"))
	{
		Active = EMotion::Rock;
		Duration = 11.f;
	}
	else if (ActiveName == TEXT("Swing"))
	{
		Active = EMotion::Swing;
		Duration = 16.f;
		Cue = TEXT("Amb_MetalSway");
	}
	else
	{
		return;
	}
	if ((Active == EMotion::Nudge || Active == EMotion::Roll) && Travel.Size() < 3.0)
	{
		Active = EMotion::None;
		return;
	}
	Sound = BSWorld::PlayCueAttached(this, CueOverride.IsNone() ? Cue : CueOverride, MeshComponent);
	SetActorTickEnabled(true);
}

void ABSPropAnimator::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Elapsed += DeltaSeconds;
	const float Alpha = FMath::Clamp(Elapsed / Duration, 0.f, 1.f);
	switch (Active)
	{
	case EMotion::Nudge:
	case EMotion::Roll:
	{
		// A shove starts abruptly and runs out; a rolling chair also needs a moment to get going.
		const float Eased = Active == EMotion::Nudge ? 1.f - FMath::Pow(1.f - Alpha, 3.f) : FMath::InterpEaseInOut(0.f, 1.f, Alpha, 1.8f);
		const FQuat Rotation = FQuat(FVector::UpVector, FMath::DegreesToRadians(static_cast<double>(Turn * Eased))) * Start.GetRotation();
		SetActorLocationAndRotation(Start.GetLocation() + Travel * Eased, Rotation);
		break;
	}
	case EMotion::Rock:
	case EMotion::Swing:
	{
		const bool bRock = Active == EMotion::Rock;
		const float Period = bRock ? 1.7f : 2.3f;
		const float Swell = FMath::Min(1.f, Elapsed / (Period * 0.5f));
		const float Envelope = Swell * FMath::Square(1.f - Alpha);
		const float Wave = FMath::Sin(Elapsed * UE_TWO_PI / Period);
		const float Angle = (bRock ? RockDegrees : SwingDegrees) * Envelope * Wave;
		SetActorRotation(Start.GetRotation() * FQuat(FRotator(Angle, 0.0, bRock ? 0.0 : Angle * 0.3)));
		// Wood groans at the turning points.
		if (bRock && FMath::Abs(Wave) > 0.92f && bCreakArmed && Envelope > 0.15f)
		{
			bCreakArmed = false;
			BSWorld::PlayCueAt(this, CueOverride.IsNone() ? FName(TEXT("Amb_WoodCreak")) : CueOverride, GetActorLocation(), Envelope);
		}
		else if (FMath::Abs(Wave) < 0.4f) { bCreakArmed = true; }
		break;
	}
	default:
		break;
	}
	if (Alpha >= 1.f) { Finish(); }
}

void ABSPropAnimator::Stop()
{
	if (IsPlaying()) { Finish(); }
}

void ABSPropAnimator::Finish()
{
	if (Active == EMotion::Rock || Active == EMotion::Swing) { SetActorRotation(Start.GetRotation()); }
	Active = EMotion::None;
	SetActorTickEnabled(false);
	if (UAudioComponent* Playing = Sound.Get()) { Playing->FadeOut(0.2f, 0.f); }
	Sound = nullptr;
	OnMotionFinished.Broadcast(ActiveName);
}

FName ABSPropAnimator::GetSaveId_Implementation() const
{
	return PersistentId.IsNone() ? PropId : PersistentId;
}

void ABSPropAnimator::CaptureState_Implementation(FBSActorState& OutState) const
{
	// A rocking object is saved at rest.
	const FTransform Place = Active == EMotion::Rock || Active == EMotion::Swing ? Start : GetActorTransform();
	if (!Place.Equals(Home, 0.5)) { BSState::SetTransform(OutState, TEXT("Transform"), Place); }
}

void ABSPropAnimator::RestoreState_Implementation(const FBSActorState& State)
{
	FTransform Saved;
	if (BSState::GetTransform(State, TEXT("Transform"), Saved)) { SetActorTransform(Saved); }
}

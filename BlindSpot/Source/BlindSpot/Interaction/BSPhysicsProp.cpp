#include "Interaction/BSPhysicsProp.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/World.h"
#include "Interaction/BSInteractionComponent.h"
#include "Interaction/BSWorldHelpers.h"
#include "Player/BSPlayerCharacter.h"
#include "TimerManager.h"

namespace BSPhysicsPropTuning
{
	/** Objects dropped onto the level at load must not be heard settling. */
	constexpr double SettleSeconds = 1.5;
	constexpr float QuietSpeed = 45.f;
	constexpr float LoudSpeed = 700.f;
	constexpr double ImpactInterval = 0.12;
}

ABSPhysicsProp::ABSPhysicsProp()
{
	MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	MeshComponent->SetMobility(EComponentMobility::Movable);
	MeshComponent->SetCollisionProfileName(UCollisionProfile::PhysicsActor_ProfileName);
	MeshComponent->SetSimulatePhysics(true);
	MeshComponent->SetNotifyRigidBodyCollision(true);
	MeshComponent->SetCanEverAffectNavigation(false);
	MeshComponent->BodyInstance.bStartAwake = false;
	SetRootComponent(MeshComponent);
}

UPrimitiveComponent* ABSPhysicsProp::GetBody() const
{
	return MeshComponent;
}

void ABSPhysicsProp::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(MeshComponent, Mesh);
	if (MassKg > 0.f) { MeshComponent->SetMassOverrideInKg(NAME_None, MassKg, true); }
}

void ABSPhysicsProp::BeginPlay()
{
	Super::BeginPlay();
	InitialTransform = GetActorTransform();
	NextImpactTime = GetWorld()->GetTimeSeconds() + BSPhysicsPropTuning::SettleSeconds;
	MeshComponent->OnComponentHit.AddDynamic(this, &ABSPhysicsProp::HandleHit);
}

bool ABSPhysicsProp::CanInteract_Implementation(APawn* InstigatorPawn) const
{
	return bCarryable && !bIsCarried && MeshComponent->IsSimulatingPhysics() && Super::CanInteract_Implementation(InstigatorPawn);
}

FName ABSPhysicsProp::ResolvePromptKey(const APawn* InstigatorPawn) const
{
	return TEXT("Prompt_PickUp");
}

void ABSPhysicsProp::BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit)
{
	const ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(InstigatorPawn);
	if (UBSInteractionComponent* Interaction = Player ? Player->GetInteraction() : nullptr) { Interaction->BeginCarry(this); }
}

void ABSPhysicsProp::NotifyCarried(bool bCarried, APawn* Carrier)
{
	bIsCarried = bCarried;
	LastCarrier = Carrier;
	if (bCarried)
	{
		GetWorldTimerManager().ClearTimer(GraceTimer);
		// Otherwise the held prop would push the player around.
		MeshComponent->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		MeshComponent->WakeAllRigidBodies();
	}
	else
	{
		GetWorldTimerManager().SetTimer(GraceTimer, this, &ABSPhysicsProp::EndThrowerGrace, 0.4f, false);
	}
}

void ABSPhysicsProp::EndThrowerGrace()
{
	MeshComponent->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
}

void ABSPhysicsProp::HandleHit(UPrimitiveComponent* HitComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit)
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now < NextImpactTime) { return; }
	const float BodyMass = FMath::Max(MeshComponent->GetMass(), 0.05f);
	const float SpeedChange = static_cast<float>(NormalImpulse.Size()) / BodyMass;
	if (SpeedChange < BSPhysicsPropTuning::QuietSpeed) { return; }

	NextImpactTime = Now + BSPhysicsPropTuning::ImpactInterval;
	const float Strength = FMath::Clamp((SpeedChange - BSPhysicsPropTuning::QuietSpeed) / (BSPhysicsPropTuning::LoudSpeed - BSPhysicsPropTuning::QuietSpeed), 0.f, 1.f);
	const FVector Location = Hit.ImpactPoint;
	BSWorld::PlayImpact(this, Surface, Location, FMath::Max(Strength, 0.05f));

	// Heavy things carry further: a chair is louder than a cup at the same speed.
	const float MassFactor = FMath::GetMappedRangeValueClamped(FVector2f(0.2f, 12.f), FVector2f(0.45f, 1.f), BodyMass);
	const float SurfaceFactor = Surface == EBSSurface::Fabric ? 0.25f : 1.f;
	AActor* Source = LastCarrier.IsValid() ? static_cast<AActor*>(LastCarrier.Get()) : this;
	BSWorld::MakeNoise(this, Location, Strength * MassFactor * SurfaceFactor, EBSNoiseType::ObjectImpact, Source);
}

void ABSPhysicsProp::CaptureState_Implementation(FBSActorState& OutState) const
{
	if (!GetActorTransform().Equals(InitialTransform, 1.0)) { BSState::SetTransform(OutState, TEXT("Transform"), GetActorTransform()); }
}

void ABSPhysicsProp::RestoreState_Implementation(const FBSActorState& State)
{
	FTransform Saved;
	if (BSState::GetTransform(State, TEXT("Transform"), Saved))
	{
		SetActorTransform(Saved, false, nullptr, ETeleportType::ResetPhysics);
		NextImpactTime = GetWorld()->GetTimeSeconds() + BSPhysicsPropTuning::SettleSeconds;
	}
}

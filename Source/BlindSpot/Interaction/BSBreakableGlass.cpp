#include "Interaction/BSBreakableGlass.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/DamageEvents.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Interaction/BSPhysicsProp.h"
#include "Interaction/BSWorldHelpers.h"
#include "Materials/MaterialInterface.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

ABSBreakableGlass::ABSBreakableGlass()
{
	MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	MeshComponent->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	MeshComponent->SetNotifyRigidBodyCollision(true);
	SetRootComponent(MeshComponent);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	FallbackShard = Cube.Object;
}

void ABSBreakableGlass::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(MeshComponent, Mesh);
}

void ABSBreakableGlass::BeginPlay()
{
	Super::BeginPlay();
	MeshComponent->OnComponentHit.AddDynamic(this, &ABSBreakableGlass::HandleHit);
}

void ABSBreakableGlass::HandleHit(UPrimitiveComponent* HitComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit)
{
	if (bBroken) { return; }
	double Strength = NormalImpulse.Size();
	FVector Direction = -NormalImpulse;
	if (OtherComp && OtherComp->IsSimulatingPhysics())
	{
		// The solver splits a contact over several callbacks; the momentum change is the better measure.
		const FVector Momentum = OtherComp->GetPhysicsLinearVelocity() * OtherComp->GetMass();
		if (Momentum.Size() > Strength)
		{
			Strength = Momentum.Size();
			Direction = Momentum;
		}
	}
	if (Strength >= BreakImpulse) { Break(Hit.ImpactPoint, Direction.GetSafeNormal() * Strength, OtherActor); }
}

float ABSBreakableGlass::TakeDamage(float DamageAmount, const FDamageEvent& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	const float Applied = Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);
	if (DamageAmount > 0.f)
	{
		const FVector Center = MeshComponent->Bounds.Origin;
		const FVector Direction = DamageCauser ? (Center - DamageCauser->GetActorLocation()).GetSafeNormal() : GetActorRightVector();
		Break(Center, Direction * BreakImpulse * 2.0, DamageCauser);
	}
	return Applied;
}

void ABSBreakableGlass::Break(FVector Origin, FVector Impulse, AActor* Source)
{
	if (bBroken) { return; }
	bBroken = true;
	SpawnShards(Origin, Impulse);
	ShowBroken();
	if (UNiagaraSystem* Effect = BreakEffect.IsNull() ? nullptr : BreakEffect.LoadSynchronous())
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, Effect, Origin, Impulse.Rotation());
	}
	BSWorld::PlayCueAt(this, TEXT("Glass_Break"), Origin);
	BSWorld::MakeNoise(this, Origin, 1.f, EBSNoiseType::GlassBreak, Source ? Source : this);
	OnBroken.Broadcast(this);
}

void ABSBreakableGlass::ShowBroken()
{
	UStaticMesh* Remains = BrokenMesh.IsNull() ? nullptr : BrokenMesh.LoadSynchronous();
	if (Remains)
	{
		MeshComponent->SetStaticMesh(Remains);
	}
	else
	{
		MeshComponent->SetVisibility(false);
	}
	MeshComponent->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void ABSBreakableGlass::SpawnShards(const FVector& Origin, const FVector& Impulse)
{
	UStaticMesh* Custom = ShardMesh.IsNull() ? nullptr : ShardMesh.LoadSynchronous();
	UStaticMesh* Shape = Custom ? Custom : FallbackShard.Get();
	const UStaticMesh* Pane = MeshComponent->GetStaticMesh();
	if (!Shape || !Pane || ShardCount <= 0) { return; }

	const FBox Local = Pane->GetBoundingBox();
	const FTransform PaneTransform = MeshComponent->GetComponentTransform();
	UMaterialInterface* Glass = MeshComponent->GetMaterial(0);
	for (int32 Index = 0; Index < ShardCount; ++Index)
	{
		UStaticMeshComponent* Shard = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		const FVector Place = PaneTransform.TransformPosition(FMath::RandPointInBox(Local));
		if (Custom)
		{
			Shard->SetWorldScale3D(FVector(FMath::FRandRange(0.6, 1.3)));
		}
		else
		{
			Shard->SetWorldScale3D(FVector(FMath::FRandRange(0.03, 0.14), 0.004, FMath::FRandRange(0.04, 0.18)));
		}
		Shard->SetWorldLocationAndRotation(Place, PaneTransform.GetRotation() * FQuat(FRotator(FMath::FRandRange(-180.0, 180.0), 0.0, 0.0)));
		Shard->SetStaticMesh(Shape);
		if (Glass) { Shard->SetMaterial(0, Glass); }
		Shard->SetCastShadow(false);
		Shard->SetCanEverAffectNavigation(false);
		Shard->SetCollisionProfileName(UCollisionProfile::PhysicsActor_ProfileName);
		// Pieces may not block the player, the creature or the interaction trace.
		Shard->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		Shard->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
		Shard->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		Shard->RegisterComponent();
		Shard->SetSimulatePhysics(true);
		const double Closeness = 1.0 / (1.0 + FVector::Dist(Place, Origin) / 35.0);
		const FVector Outward = Impulse.GetSafeNormal() * FMath::Clamp(Impulse.Size() * 0.35, 40.0, 320.0) * Closeness;
		Shard->SetPhysicsLinearVelocity(Outward + FMath::VRand() * 45.0);
		Shard->SetPhysicsAngularVelocityInDegrees(FMath::VRand() * 500.0);
		Shards.Add(Shard);
	}
	GetWorldTimerManager().SetTimer(ShardTimer, this, &ABSBreakableGlass::ClearShards, FMath::Max(ShardLifetime, 1.f), false);
}

void ABSBreakableGlass::ClearShards()
{
	// Stay as long as somebody is looking at them.
	if (BSWorld::IsPlayerFacing(this, MeshComponent->Bounds.Origin, 1500.f, 0.3f))
	{
		GetWorldTimerManager().SetTimer(ShardTimer, this, &ABSBreakableGlass::ClearShards, 2.f, false);
		return;
	}
	for (UStaticMeshComponent* Shard : Shards) { if (Shard) { Shard->DestroyComponent(); } }
	Shards.Reset();
}

void ABSBreakableGlass::CaptureState_Implementation(FBSActorState& OutState) const
{
	BSState::SetBool(OutState, TEXT("Broken"), bBroken);
}

void ABSBreakableGlass::RestoreState_Implementation(const FBSActorState& State)
{
	if (BSState::GetBool(State, TEXT("Broken"), false) && !bBroken)
	{
		bBroken = true;
		ShowBroken();
	}
}

#include "Environment/BSWaterVolume.h"

#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Environment/BSRippleSubsystem.h"
#include "GameFramework/Character.h"
#include "Interaction/BSWorldHelpers.h"
#include "Materials/MaterialInterface.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "Player/BSPlayerCharacter.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

ABSWaterVolume::ABSWaterVolume()
{
	PrimaryActorTick.bCanEverTick = false;
	SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(SceneRoot);

	Volume = CreateDefaultSubobject<UBoxComponent>(TEXT("Volume"));
	Volume->SetupAttachment(SceneRoot);
	Volume->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Volume->SetCollisionObjectType(ECC_WorldDynamic);
	Volume->SetCollisionResponseToAllChannels(ECR_Ignore);
	Volume->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Volume->SetGenerateOverlapEvents(true);
	Volume->SetCanEverAffectNavigation(false);

	Surface = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Surface"));
	Surface->SetupAttachment(SceneRoot);
	Surface->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	Surface->SetCanEverAffectNavigation(false);
	Surface->SetCastShadow(false);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
	FallbackPlane = Plane.Object;
}

void ABSWaterVolume::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(Surface, SurfaceMesh);
	if (!Surface->GetStaticMesh()) { Surface->SetStaticMesh(FallbackPlane); }
	if (UMaterialInterface* Material = SurfaceMaterial.IsNull() ? nullptr : SurfaceMaterial.LoadSynchronous()) { Surface->SetMaterial(0, Material); }
	if (const UStaticMesh* Shape = Surface->GetStaticMesh())
	{
		const FBox Box = Shape->GetBoundingBox();
		const FVector Size = Box.GetSize().ComponentMax(FVector(1.0));
		Surface->SetRelativeScale3D(FVector(Extent.X * 2.0 / Size.X, Extent.Y * 2.0 / Size.Y, 1.0));
	}
	ApplyDepth();
}

void ABSWaterVolume::ApplyDepth()
{
	// Reaches a little below the floor and above the surface so that stairs and jumps count.
	Volume->SetBoxExtent(FVector(Extent.X, Extent.Y, DepthCm * 0.5f + 10.f));
	Volume->SetRelativeLocation(FVector(0.0, 0.0, DepthCm * 0.5f));
	if (const UStaticMesh* Shape = Surface->GetStaticMesh())
	{
		const FBox Box = Shape->GetBoundingBox();
		const FVector Middle = Box.GetCenter() * Surface->GetRelativeScale3D();
		Surface->SetRelativeLocation(FVector(-Middle.X, -Middle.Y, DepthCm - Box.Max.Z));
	}
}

void ABSWaterVolume::SetDepth(float Cm)
{
	const float Wanted = FMath::Max(Cm, 0.f);
	if (FMath::IsNearlyEqual(Wanted, DepthCm, 0.001f)) { return; }
	DepthCm = Wanted;
	ApplyDepth();
}

void ABSWaterVolume::BeginPlay()
{
	Super::BeginPlay();
	LoadedRipple = RippleSystem.IsNull() ? nullptr : RippleSystem.LoadSynchronous();
	Volume->OnComponentBeginOverlap.AddDynamic(this, &ABSWaterVolume::HandleBegin);
	Volume->OnComponentEndOverlap.AddDynamic(this, &ABSWaterVolume::HandleEnd);
	TArray<AActor*> Inside;
	Volume->GetOverlappingActors(Inside, ACharacter::StaticClass());
	for (AActor* Actor : Inside) { AddWader(Actor); }
	ScheduleDrip();
}

void ABSWaterVolume::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	for (const FWader& Wader : Waders)
	{
		if (ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(Wader.Character.Get())) { Player->SetWaterDepth(0.f); }
	}
	Waders.Reset();
	Super::EndPlay(EndPlayReason);
}

float ABSWaterVolume::GetSurfaceZ() const
{
	return static_cast<float>(GetActorLocation().Z) + DepthCm;
}

void ABSWaterVolume::HandleBegin(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult)
{
	AddWader(OtherActor);
}

void ABSWaterVolume::AddWader(AActor* Actor)
{
	ACharacter* Character = Cast<ACharacter>(Actor);
	if (!Character || Waders.ContainsByPredicate([Character](const FWader& Wader) { return Wader.Character.Get() == Character; })) { return; }
	FWader& Added = Waders.AddDefaulted_GetRef();
	Added.Character = Character;
	Added.LastRipple = Character->GetActorLocation() + FVector(1000.0, 0.0, 0.0);
	if (!GetWorldTimerManager().IsTimerActive(WadeTimer))
	{
		GetWorldTimerManager().SetTimer(WadeTimer, this, &ABSWaterVolume::UpdateWaders, 0.1f, true, 0.f);
	}
}

void ABSWaterVolume::HandleEnd(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex)
{
	const ACharacter* Character = Cast<ACharacter>(OtherActor);
	// Another component of the same character may still be inside.
	if (!Character || Volume->IsOverlappingActor(Character)) { return; }
	Waders.RemoveAll([Character](const FWader& Wader) { return Wader.Character.Get() == Character; });
	if (ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(OtherActor)) { Player->SetWaterDepth(0.f); }
}

void ABSWaterVolume::UpdateWaders()
{
	Waders.RemoveAll([](const FWader& Wader) { return !Wader.Character.IsValid(); });
	if (Waders.IsEmpty())
	{
		GetWorldTimerManager().ClearTimer(WadeTimer);
		return;
	}
	for (FWader& Wader : Waders)
	{
		ACharacter* Character = Wader.Character.Get();
		const FVector Location = Character->GetActorLocation();
		const double Feet = Location.Z - Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		const float Depth = FMath::Max(0.f, static_cast<float>(GetSurfaceZ() - Feet));
		if (ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(Character)) { Player->SetWaterDepth(Depth); }

		// A hidden creature leaves no trace in the water.
		const bool bVisibleBody = !Character->IsHidden() && Character->GetActorEnableCollision();
		if (Depth > 1.f && bVisibleBody && FVector::DistSquared2D(Location, Wader.LastRipple) > FMath::Square(StrideCm))
		{
			Wader.LastRipple = Location;
			const float Pace = static_cast<float>(Character->GetVelocity().Size2D());
			SpawnRipple(FVector(Location.X, Location.Y, GetSurfaceZ()), FMath::Clamp(0.3f + Pace / 500.f, 0.3f, 1.f));
		}
	}
}

void ABSWaterVolume::SpawnRipple(FVector Location, float Strength01)
{
	if (UBSRippleSubsystem* Ripples = BSWorld::WorldSubsystem<UBSRippleSubsystem>(this)) { Ripples->AddRipple(Location, Strength01); }
	if (LoadedRipple)
	{
		if (UNiagaraComponent* Effect = UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, LoadedRipple, Location))
		{
			Effect->SetVariableFloat(TEXT("Strength"), Strength01);
		}
	}
}

void ABSWaterVolume::ScheduleDrip()
{
	if (MaxDripInterval <= 0.f) { return; }
	const float Shortest = FMath::Max(MinDripInterval, 0.1f);
	GetWorldTimerManager().SetTimer(DripTimer, this, &ABSWaterVolume::Drip, FMath::FRandRange(Shortest, FMath::Max(Shortest, MaxDripInterval)), false);
}

void ABSWaterVolume::Drip()
{
	ScheduleDrip();
	const FVector Local = DripPoints.IsEmpty()
		? FVector(FMath::FRandRange(-Extent.X, Extent.X) * 0.95, FMath::FRandRange(-Extent.Y, Extent.Y) * 0.95, 0.0)
		: DripPoints[FMath::RandHelper(DripPoints.Num())];
	FVector Place = GetActorTransform().TransformPosition(Local);
	Place.Z = GetSurfaceZ();
	if (!BSWorld::IsPlayerFacing(this, Place, 3000.f, -1.f)) { return; }
	SpawnRipple(Place, FMath::FRandRange(0.12f, 0.3f));
	BSWorld::PlayCueAt(this, DripCue, Place, 0.6f);
}

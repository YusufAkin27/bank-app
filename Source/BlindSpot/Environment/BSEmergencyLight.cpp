#include "Environment/BSEmergencyLight.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Environment/BSPowerSubsystem.h"
#include "Interaction/BSWorldHelpers.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "TimerManager.h"

ABSEmergencyLight::ABSEmergencyLight()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	MeshComponent->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	MeshComponent->SetCanEverAffectNavigation(false);
	MeshComponent->SetCastShadow(false);
	SetRootComponent(MeshComponent);
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(MeshComponent);
	Light->SetIntensityUnits(ELightUnits::Lumens);
	Light->SetSourceRadius(3.f);
}

void ABSEmergencyLight::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(MeshComponent, Mesh);
	const UStaticMesh* Housing = MeshComponent->GetStaticMesh();
	Light->SetRelativeLocation((Housing ? Housing->GetBoundingBox().GetCenter() : FVector::ZeroVector) + LightOffset);
	Light->SetUseTemperature(bCaged);
	Light->SetTemperature(BulbTemperature);
	Light->SetLightColor(bCaged ? FLinearColor::White : LightColor);
	Light->SetAttenuationRadius(AttenuationRadius);
	Light->SetVolumetricScatteringIntensity(VolumetricScattering);
	Light->SetIntensity(Lumens);
}

void ABSEmergencyLight::BeginPlay()
{
	Super::BeginPlay();
	BSWorld::CollectScalarMaterials(MeshComponent, TEXT("EmissiveStrength"), Emissives, EmissiveBase);
	UBSPowerSubsystem* Power = BSWorld::WorldSubsystem<UBSPowerSubsystem>(this);
	bLit = bAlwaysOn || (Power && !Circuit.IsNone() && !Power->IsCircuitPowered(Circuit));
	Level = bLit ? 1.f : 0.f;
	ApplyLevel();
	if (Power && !bAlwaysOn) { Power->OnCircuitChanged.AddDynamic(this, &ABSEmergencyLight::HandleCircuitChanged); }
}

void ABSEmergencyLight::HandleCircuitChanged(FName ChangedCircuit, bool bPowered)
{
	if (ChangedCircuit != Circuit || Circuit.IsNone()) { return; }
	FTimerManager& Timers = GetWorldTimerManager();
	Timers.ClearTimer(SwitchTimer);
	if (bPowered)
	{
		Timers.SetTimer(SwitchTimer, this, &ABSEmergencyLight::GoDark, 1.2f, false);
		return;
	}
	const UBSPowerSubsystem* Power = BSWorld::WorldSubsystem<UBSPowerSubsystem>(this);
	const float Front = Power ? Power->GetShutdownDelay(Circuit, GetActorLocation()) : 0.f;
	Timers.SetTimer(SwitchTimer, this, &ABSEmergencyLight::LightUp, FMath::Max(Front + SwitchDelay, 0.01f), false);
}

void ABSEmergencyLight::LightUp()
{
	bLit = true;
	SetActorTickEnabled(true);
	BSWorld::PlayImpact(this, EBSSurface::Metal, GetActorLocation(), 0.12f);
}

void ABSEmergencyLight::GoDark()
{
	bLit = false;
	SetActorTickEnabled(true);
}

void ABSEmergencyLight::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Level = FMath::FInterpConstantTo(Level, bLit ? 1.f : 0.f, DeltaSeconds, 1.6f);
	ApplyLevel();
	if (Level == (bLit ? 1.f : 0.f)) { SetActorTickEnabled(false); }
}

void ABSEmergencyLight::ApplyLevel()
{
	// Filament: dull glow first, full light late.
	const float Glow = Level * Level;
	Light->SetIntensity(Lumens * Glow);
	Light->SetVisibility(Glow > 0.f);
	for (int32 Index = 0; Index < Emissives.Num(); ++Index)
	{
		Emissives[Index]->SetScalarParameterValue(TEXT("EmissiveStrength"), EmissiveBase[Index] * Glow);
	}
}

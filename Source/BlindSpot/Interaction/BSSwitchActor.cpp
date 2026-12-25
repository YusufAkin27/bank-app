#include "Interaction/BSSwitchActor.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Environment/BSPowerSubsystem.h"
#include "GameFramework/Pawn.h"
#include "Interaction/BSWorldHelpers.h"

ABSSwitchActor::ABSSwitchActor()
{
	MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	MeshComponent->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
	MeshComponent->SetCanEverAffectNavigation(false);
	SetRootComponent(MeshComponent);
	LeverComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Lever"));
	LeverComponent->SetupAttachment(MeshComponent);
	LeverComponent->SetMobility(EComponentMobility::Movable);
	LeverComponent->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
}

void ABSSwitchActor::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(MeshComponent, Mesh);
	BSWorld::ApplyMesh(LeverComponent, LeverMesh);
	bOn = bStartOn;
	ApplyLever();
}

void ABSSwitchActor::BeginPlay()
{
	Super::BeginPlay();
	bOn = bStartOn;
	if (!bOn) { ApplyCircuit(); }
	ApplyLever();
}

void ABSSwitchActor::SetOn(bool bNewOn)
{
	if (bOn == bNewOn) { return; }
	bOn = bNewOn;
	ApplyLever();
	ApplyCircuit();
	BSWorld::SetStoryFlag(this, SetFlag, bOn ? 1 : 0);
	OnSwitched.Broadcast(this, bOn);
}

void ABSSwitchActor::ApplyCircuit() const
{
	UBSPowerSubsystem* Power = Circuit.IsNone() ? nullptr : BSWorld::WorldSubsystem<UBSPowerSubsystem>(this);
	if (!Power) { return; }
	if (bMainBreaker) { Power->SetCircuitPowered(Circuit, bOn); } else { Power->SetCircuitSwitched(Circuit, bOn); }
}

void ABSSwitchActor::ApplyLever()
{
	LeverComponent->SetRelativeRotation(FRotator(0.0, 0.0, bOn ? -LeverAngle : LeverAngle));
}

FName ABSSwitchActor::ResolvePromptKey(const APawn* InstigatorPawn) const
{
	return bOn ? TEXT("Prompt_SwitchOff") : TEXT("Prompt_SwitchOn");
}

void ABSSwitchActor::BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit)
{
	BSWorld::PlayCueAt(this, TEXT("Flashlight_Click"), GetActorLocation());
	BSWorld::MakeNoise(this, GetActorLocation(), 0.06f, EBSNoiseType::Distraction, InstigatorPawn);
	SetOn(!bOn);
}

bool ABSSwitchActor::GetHandTarget_Implementation(FTransform& OutTransform) const
{
	OutTransform = FTransform((-GetActorRightVector()).Rotation(), MeshComponent->Bounds.Origin + GetActorRightVector() * 3.0);
	return true;
}

void ABSSwitchActor::CaptureState_Implementation(FBSActorState& OutState) const
{
	BSState::SetBool(OutState, TEXT("On"), bOn);
}

void ABSSwitchActor::RestoreState_Implementation(const FBSActorState& State)
{
	bOn = BSState::GetBool(State, TEXT("On"), bOn);
	ApplyLever();
	// The supply itself is saved with the circuits.
	if (!bMainBreaker) { ApplyCircuit(); }
}

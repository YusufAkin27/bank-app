#include "Interaction/BSDrawerActor.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Interaction/BSPhysicsProp.h"
#include "Interaction/BSWorldHelpers.h"

ABSDrawerActor::ABSDrawerActor()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(SceneRoot);
	BodyComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	BodyComponent->SetupAttachment(SceneRoot);
	DrawerComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Drawer"));
	DrawerComponent->SetupAttachment(SceneRoot);
	DrawerComponent->SetMobility(EComponentMobility::Movable);
	DrawerComponent->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
	DrawerComponent->SetCanEverAffectNavigation(false);
}

void ABSDrawerActor::ConfigureModel()
{
	BSLogic::FDoorParams Params;
	Params.MaxTravel = TravelCm;
	Params.Damping = 7.f;
	Params.MaxSpeed = 220.f;
	Params.DriveAcceleration = 500.f;
	Params.LatchTravel = 0.8f;
	Params.StopRestitution = 0.08f;
	Params.SettleSpeed = 0.8f;
	Model.Configure(Params);
}

void ABSDrawerActor::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(BodyComponent, BodyMesh);
	BSWorld::ApplyMesh(DrawerComponent, DrawerMesh);
	ApplyTravel();
}

void ABSDrawerActor::BeginPlay()
{
	Super::BeginPlay();
	ConfigureModel();
	AttachContents();
}

void ABSDrawerActor::ApplyTravel()
{
	DrawerComponent->SetRelativeLocation(DrawerOffset + SlideAxis.GetSafeNormal() * Model.GetTravel());
}

void ABSDrawerActor::AttachContents()
{
	if (!DrawerComponent->GetStaticMesh()) { return; }
	const FBox Inside = DrawerComponent->Bounds.GetBox().ExpandBy(FVector(1.0, 1.0, 8.0));
	for (TActorIterator<ABSInteractableActor> It(GetWorld()); It; ++It)
	{
		// Simulated props are carried by friction instead.
		if (*It == this || It->IsA<ABSPhysicsProp>() || It->IsA<ABSDrawerActor>() || It->GetAttachParentActor()) { continue; }
		if (It->IsRootComponentMovable() && Inside.IsInsideOrOn(It->GetActorLocation()))
		{
			It->AttachToComponent(DrawerComponent, FAttachmentTransformRules::KeepWorldTransform);
		}
	}
}

void ABSDrawerActor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const BSLogic::FDoorStep Step = Model.Step(DeltaSeconds);
	if (Step.bMoved) { ApplyTravel(); }
	const float SpeedAbs = FMath::Abs(Model.GetSpeed());
	const double Now = GetWorld()->GetTimeSeconds();
	if (SpeedAbs > 6.f && Now >= NextSoundTime)
	{
		NextSoundTime = Now + 0.9;
		const float Strength = FMath::Clamp(SpeedAbs / 150.f, 0.15f, 1.f);
		BSWorld::PlayCueAt(this, TEXT("Drawer"), DrawerComponent->Bounds.Origin, Strength);
		BSWorld::MakeNoise(this, DrawerComponent->Bounds.Origin, Strength * 0.3f, EBSNoiseType::Door, this);
	}
	if ((Step.bLatched || Step.bHitStop) && Step.ImpactSpeed > 60.f)
	{
		BSWorld::PlayImpact(this, EBSSurface::Wood, DrawerComponent->Bounds.Origin, Step.ImpactSpeed / 220.f);
	}
	if (!Model.IsAwake() && !bDragging) { SetActorTickEnabled(false); }
}

EBSInteractionType ABSDrawerActor::GetInteractionType_Implementation() const
{
	return EBSInteractionType::Drag;
}

FName ABSDrawerActor::ResolvePromptKey(const APawn* InstigatorPawn) const
{
	return Model.GetTravel01() > 0.4f ? TEXT("Prompt_CloseDrawer") : TEXT("Prompt_OpenDrawer");
}

void ABSDrawerActor::BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit)
{
	bDragging = true;
	DragAmount = 0.f;
	DragStartTime = GetWorld()->GetTimeSeconds();
	SetActorTickEnabled(true);
}

void ABSDrawerActor::DragInteract_Implementation(APawn* InstigatorPawn, FVector2D LookDelta, float DeltaTime)
{
	if (!bDragging || !InstigatorPawn || LookDelta.IsNearlyZero()) { return; }
	const FVector Axis = GetActorTransform().TransformVectorNoScale(SlideAxis.GetSafeNormal());
	const FRotationMatrix View(FRotator(0.0, InstigatorPawn->GetViewRotation().Yaw, 0.0));
	const double Along = FVector::DotProduct(Axis, View.GetUnitAxis(EAxis::X)) * LookDelta.Y
		+ FVector::DotProduct(Axis, View.GetUnitAxis(EAxis::Y)) * LookDelta.X;
	DragAmount += static_cast<float>(FMath::Abs(Along));
	Model.Push(static_cast<float>(Along) * DragGain);
}

void ABSDrawerActor::EndInteract_Implementation(APawn* InstigatorPawn)
{
	if (!bDragging) { return; }
	bDragging = false;
	if (GetWorld()->GetTimeSeconds() - DragStartTime < 0.25 && DragAmount < 1.5f)
	{
		Model.DriveTo(Model.GetTravel01() > 0.4f ? 0.f : TravelCm, 55.f);
		SetActorTickEnabled(true);
	}
}

bool ABSDrawerActor::GetHandTarget_Implementation(FTransform& OutTransform) const
{
	const FBoxSphereBounds& Box = DrawerComponent->Bounds;
	const FVector Axis = GetActorTransform().TransformVectorNoScale(SlideAxis.GetSafeNormal());
	const double Reach = FVector::DotProduct(Box.BoxExtent, Axis.GetAbs());
	OutTransform = FTransform((-Axis).Rotation(), Box.Origin + Axis * (Reach + 3.0));
	return true;
}

void ABSDrawerActor::CaptureState_Implementation(FBSActorState& OutState) const
{
	BSState::SetFloat(OutState, TEXT("Travel"), Model.GetTravel());
}

void ABSDrawerActor::RestoreState_Implementation(const FBSActorState& State)
{
	ConfigureModel();
	Model.Place(BSState::GetFloat(State, TEXT("Travel"), Model.GetTravel()));
	ApplyTravel();
}

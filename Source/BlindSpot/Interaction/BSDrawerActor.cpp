#include "Interaction/BSDrawerActor.h"

#include "CollisionQueryParams.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Interaction/BSPhysicsProp.h"
#include "Interaction/BSWorldHelpers.h"
#include "Player/BSPlayerCharacter.h"
#include "TimerManager.h"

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
	FrontDoorComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FrontDoor"));
	FrontDoorComponent->SetupAttachment(SceneRoot);
	FrontDoorComponent->SetMobility(EComponentMobility::Movable);
	FrontDoorComponent->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
	FrontDoorComponent->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	FrontDoorComponent->SetCanEverAffectNavigation(false);
}

bool ABSDrawerActor::IsFrontDoorOpen() const
{
	return !HasFrontDoor() || FrontDoor.GetTravel01() > 0.8f;
}

void ABSDrawerActor::DriveFrontDoor(bool bOpen)
{
	GetWorldTimerManager().ClearTimer(FrontDoorTimer);
	FrontDoor.DriveTo(bOpen ? FrontDoorAngle : 0.f, bOpen ? 130.f : 170.f);
	if (bOpen)
	{
		BSWorld::PlayCueAttached(this, TEXT("Locker_Open"), FrontDoorComponent);
		BSWorld::MakeNoise(this, FrontDoorComponent->Bounds.Origin, 0.25f, EBSNoiseType::Door, this);
	}
	SetActorTickEnabled(true);
}

void ABSDrawerActor::CloseFrontDoor()
{
	if (Model.IsLatched()) { DriveFrontDoor(false); }
}

bool ABSDrawerActor::IsPawnInTheWay() const
{
	const UStaticMesh* Tray = DrawerComponent->GetStaticMesh();
	if (!Tray || TravelCm < 60.f) { return false; }
	const FBox Box = Tray->GetBoundingBox();
	const FTransform& Frame = DrawerComponent->GetComponentTransform();
	const FCollisionShape Shape = FCollisionShape::MakeBox(Box.GetExtent() * Frame.GetScale3D().GetAbs() + FVector(1.0));
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_Pawn);
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(BSTray), false, this);
	return GetWorld()->OverlapAnyTestByObjectType(Frame.TransformPosition(Box.GetCenter()), Frame.GetRotation(), Objects, Shape, Params);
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

	BSLogic::FDoorParams Hinged;
	Hinged.MaxTravel = FrontDoorAngle;
	Hinged.Damping = 4.f;
	Hinged.DriveAcceleration = 260.f;
	FrontDoor.Configure(Hinged);
}

void ABSDrawerActor::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(BodyComponent, BodyMesh);
	BSWorld::ApplyMesh(DrawerComponent, DrawerMesh);
	BSWorld::ApplyMesh(FrontDoorComponent, FrontDoorMesh);
	const UStaticMesh* Body = BodyComponent->GetStaticMesh();
	const FBox Box = Body ? Body->GetBoundingBox() : FBox(FVector::ZeroVector, FVector::ZeroVector);
	FrontDoorComponent->SetRelativeLocation(FrontDoorHinge.IsNearlyZero() ? FVector(Box.Min.X, Box.Max.Y, Box.Min.Z) : FrontDoorHinge);
	PlaceAtStart();
}

void ABSDrawerActor::PlaceAtStart()
{
	ConfigureModel();
	Model.Place(TravelCm * StartOpen01);
	FrontDoor.Place(StartOpen01 > 0.f ? FrontDoorAngle : 0.f);
	ApplyTravel();
}

void ABSDrawerActor::BeginPlay()
{
	Super::BeginPlay();
	// The models are not serialized with the level.
	PlaceAtStart();
	AttachContents();
}

void ABSDrawerActor::ApplyTravel()
{
	DrawerComponent->SetRelativeLocation(DrawerOffset + SlideAxis.GetSafeNormal() * Model.GetTravel());
	FrontDoorComponent->SetRelativeRotation(FRotator(0.0, FrontDoor.GetTravel(), 0.0));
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
	const BSLogic::FDoorStep DoorStep = FrontDoor.Step(DeltaSeconds);
	const BSLogic::FDoorStep Step = Model.Step(DeltaSeconds);
	if (Step.bMoved || DoorStep.bMoved) { ApplyTravel(); }
	if (Step.bMoved && Model.GetTravel() > Model.GetPreviousTravel() && IsPawnInTheWay())
	{
		Model.CancelDrive();
		Model.Reject(0.f);
		ApplyTravel();
	}
	if (DoorStep.bLatched) { BSWorld::PlayCueAttached(this, TEXT("Locker_Close"), FrontDoorComponent); }
	if (Step.bLatched && HasFrontDoor())
	{
		GetWorldTimerManager().SetTimer(FrontDoorTimer, this, &ABSDrawerActor::CloseFrontDoor, 0.5f, false);
	}
	const float SpeedAbs = FMath::Abs(Model.GetSpeed());
	const double Now = GetWorld()->GetTimeSeconds();
	if (SpeedAbs > 6.f && Now >= NextSoundTime)
	{
		NextSoundTime = Now + 0.9;
		const float Strength = FMath::Clamp(SpeedAbs / 150.f, 0.15f, 1.f);
		BSWorld::PlayCueAt(this, SlideCue, DrawerComponent->Bounds.Origin, Strength);
		BSWorld::MakeNoise(this, DrawerComponent->Bounds.Origin, Strength * 0.3f, EBSNoiseType::Door, this);
	}
	if ((Step.bLatched || Step.bHitStop) && Step.ImpactSpeed > 60.f)
	{
		BSWorld::PlayImpact(this, Surface, DrawerComponent->Bounds.Origin, Step.ImpactSpeed / 220.f);
	}
	if (!Model.IsAwake() && !FrontDoor.IsAwake() && !bDragging) { SetActorTickEnabled(false); }
}

EBSInteractionType ABSDrawerActor::GetInteractionType_Implementation() const
{
	return IsFrontDoorOpen() ? EBSInteractionType::Drag : EBSInteractionType::Press;
}

FName ABSDrawerActor::ResolvePromptKey(const APawn* InstigatorPawn) const
{
	return Model.GetTravel01() > 0.4f ? TEXT("Prompt_CloseDrawer") : TEXT("Prompt_OpenDrawer");
}

void ABSDrawerActor::BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit)
{
	if (!IsFrontDoorOpen())
	{
		if (!FrontDoor.IsDriven()) { DriveFrontDoor(true); }
		return;
	}
	GetWorldTimerManager().ClearTimer(FrontDoorTimer);
	bAimedAtFrontDoor = HasFrontDoor() && Hit.GetComponent() == FrontDoorComponent;
	bDragging = true;
	if (ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(InstigatorPawn)) { Player->PlayHands(EBSPlayerAnim::DrawerOpen); }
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
	if (ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(InstigatorPawn)) { Player->ReleaseHands(); }
	if (GetWorld()->GetTimeSeconds() - DragStartTime < 0.25 && DragAmount < 1.5f)
	{
		if (bAimedAtFrontDoor && Model.IsLatched()) { DriveFrontDoor(false); }
		else { Model.DriveTo(Model.GetTravel01() > 0.4f ? 0.f : TravelCm, FMath::Max(55.f, TravelCm * 0.6f)); }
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
	if (HasFrontDoor()) { BSState::SetBool(OutState, TEXT("FrontDoor"), FrontDoor.GetTravel01() > 0.5f || !Model.IsLatched()); }
}

void ABSDrawerActor::RestoreState_Implementation(const FBSActorState& State)
{
	ConfigureModel();
	Model.Place(BSState::GetFloat(State, TEXT("Travel"), Model.GetTravel()));
	FrontDoor.Place(BSState::GetBool(State, TEXT("FrontDoor"), !Model.IsLatched()) ? FrontDoorAngle : 0.f);
	ApplyTravel();
}

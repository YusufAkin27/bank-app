#include "Environment/BSElevatorActor.h"

#include "CollisionQueryParams.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Environment/BSExposureSubsystem.h"
#include "Environment/BSPowerSubsystem.h"
#include "Interaction/BSWorldHelpers.h"
#include "Player/BSPlayerCharacter.h"
#include "TimerManager.h"

namespace BSElevatorTuning
{
	constexpr float NoiseLoudness = 0.45f;
	constexpr double AimDegrees = 6.0;
}

ABSElevatorActor::ABSElevatorActor()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	// The passenger's movement of this frame needs the new floor height.
	PrimaryActorTick.TickGroup = TG_PrePhysics;

	SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(SceneRoot);

	const auto MakePart = [this](const TCHAR* Name, USceneComponent* Parent)
	{
		UStaticMeshComponent* Part = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Part->SetupAttachment(Parent);
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
		Part->SetCanEverAffectNavigation(false);
		return Part;
	};
	Cabin = MakePart(TEXT("Cabin"), SceneRoot);
	LeftDoor = MakePart(TEXT("LeftDoor"), Cabin);
	RightDoor = MakePart(TEXT("RightDoor"), Cabin);
	CabinButton = MakePart(TEXT("CabinButton"), Cabin);
	CabinButton->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);

	CabinLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("CabinLight"));
	CabinLight->SetupAttachment(Cabin);
	CabinLight->SetIntensityUnits(ELightUnits::Lumens);
	CabinLight->SetUseTemperature(true);
	CabinLight->SetTemperature(3900.f);
	CabinLight->SetAttenuationRadius(420.f);
	CabinLight->SetSourceRadius(9.f);
}

void ABSElevatorActor::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(Cabin, Mesh);
	// The gate takes the left door's place; there is no right one then.
	BSWorld::ApplyMesh(LeftDoor, HasGate() ? GateMesh : DoorMesh);
	BSWorld::ApplyMesh(RightDoor, HasGate() ? TSoftObjectPtr<UStaticMesh>() : DoorMesh);
	BSWorld::ApplyMesh(CabinButton, ButtonMesh);
	CabinButton->SetRelativeLocationAndRotation(CabinButtonOffset, FRotator(0.0, 180.0, 0.0));
	CabinLight->SetRelativeLocation(FVector(0.0, 0.0, CabinSize.Z - 14.0));
	ApplyCabinLight();
	PlaceAtStart();
}

void ABSElevatorActor::ApplyCabinLight()
{
	CabinLight->SetIntensity(UBSExposureSubsystem::IfDefault(CabinLumens, GetDefault<ABSElevatorActor>()->CabinLumens, UBSExposureSubsystem::LitScale(this)));
}

void ABSElevatorActor::PlaceAtStart()
{
	BSLogic::FDoorParams Params;
	Params.MaxTravel = FMath::Max(PanelWidth - 2.f, 1.f);
	Params.MaxSpeed = 200.f;
	Params.DriveAcceleration = 60.f;
	Params.StopRestitution = 0.f;
	Params.LatchTravel = 0.3f;
	Doors.Configure(Params);

	CurrentFloor = FMath::Clamp(StartFloor, 0, FMath::Max(FloorHeights.Num() - 1, 0));
	ApplyCabin(FloorHeights.IsValidIndex(CurrentFloor) ? FloorHeights[CurrentFloor] : 0.f);
	ApplyDoors();
}

void ABSElevatorActor::BeginPlay()
{
	Super::BeginPlay();
	// Not serialized with the level.
	PlaceAtStart();
	ApplyCabinLight();
	const double LandingY = CabinSize.Y * 0.5 + DoorGap;
	for (const float Height : FloorHeights)
	{
		FLanding& Landing = Landings.AddDefaulted_GetRef();
		if (!HasGate()) { Landing.Right = AddRuntimeMesh(DoorMesh, FVector(0.0, LandingY, Height), FRotator::ZeroRotator, true); }
		Landing.Left = AddRuntimeMesh(HasGate() ? GateMesh : DoorMesh, FVector(0.0, LandingY, Height), FRotator(0.0, 180.0, 0.0), true);
		const FVector Button = CallButtonOffset + FVector(0.0, 0.0, Height);
		AddRuntimeMesh(ButtonMesh, Button, FRotator::ZeroRotator, false);
		ButtonZones.Add(AddButtonZone(SceneRoot, Button));
	}
	ButtonZones.Add(AddButtonZone(Cabin, CabinButtonOffset));
	ApplyDoors();

	if (UBSPowerSubsystem* Power = BSWorld::WorldSubsystem<UBSPowerSubsystem>(this))
	{
		Power->OnCircuitChanged.AddDynamic(this, &ABSElevatorActor::HandleCircuitChanged);
	}
	ApplyPower();
}

UStaticMeshComponent* ABSElevatorActor::AddRuntimeMesh(const TSoftObjectPtr<UStaticMesh>& Asset, const FVector& Location, const FRotator& Rotation, bool bCollide)
{
	UStaticMesh* Loaded = Asset.IsNull() ? nullptr : Asset.LoadSynchronous();
	if (!Loaded) { return nullptr; }
	UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this);
	Part->SetMobility(EComponentMobility::Movable);
	Part->SetStaticMesh(Loaded);
	Part->SetCollisionProfileName(bCollide ? UCollisionProfile::BlockAllDynamic_ProfileName : UCollisionProfile::NoCollision_ProfileName);
	Part->SetCanEverAffectNavigation(false);
	Part->SetupAttachment(SceneRoot);
	Part->SetRelativeLocationAndRotation(Location, Rotation);
	Part->RegisterComponent();
	return Part;
}

UBoxComponent* ABSElevatorActor::AddButtonZone(USceneComponent* Parent, const FVector& Location)
{
	UBoxComponent* Zone = NewObject<UBoxComponent>(this);
	Zone->SetBoxExtent(FVector(7.0, 4.0, 9.0));
	Zone->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Zone->SetCollisionObjectType(ECC_WorldDynamic);
	Zone->SetCollisionResponseToAllChannels(ECR_Ignore);
	Zone->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Zone->SetGenerateOverlapEvents(false);
	Zone->SetCanEverAffectNavigation(false);
	Zone->SetupAttachment(Parent);
	Zone->SetRelativeLocation(Location);
	Zone->RegisterComponent();
	return Zone;
}

bool ABSElevatorActor::IsPowered() const
{
	const UBSPowerSubsystem* Power = BSWorld::WorldSubsystem<UBSPowerSubsystem>(this);
	return Circuit.IsNone() || !Power || Power->IsCircuitPowered(Circuit);
}

void ABSElevatorActor::HandleCircuitChanged(FName ChangedCircuit, bool bPowered)
{
	if (ChangedCircuit == Circuit) { ApplyPower(); }
}

void ABSElevatorActor::ApplyPower()
{
	const bool bPowered = IsPowered();
	CabinLight->SetVisibility(bPowered || bHaunted);
	// A journey interrupted by the blackout goes on when the power is back.
	if (bPowered && (bMoving || Doors.IsAwake())) { SetActorTickEnabled(true); }
	if (bPowered && bMoving && Speed <= 0.f) { BSWorld::PlayCueAttached(this, TEXT("Power_Up"), Cabin); }
}

bool ABSElevatorActor::IsPlayerInside() const
{
	const ABSPlayerCharacter* Player = BSWorld::GetPlayer(this);
	if (!Player) { return false; }
	const FVector Local = Cabin->GetComponentTransform().InverseTransformPosition(Player->GetActorLocation());
	return FMath::Abs(Local.X) < CabinSize.X * 0.5 && FMath::Abs(Local.Y) < CabinSize.Y * 0.5 && Local.Z > -20.0 && Local.Z < CabinSize.Z;
}

void ABSElevatorActor::CallToFloor(int32 Floor)
{
	if (!FloorHeights.IsValidIndex(Floor) || bMoving || !IsPowered()) { return; }
	if (Floor == CurrentFloor)
	{
		TargetFloor = INDEX_NONE;
		OpenDoors();
		return;
	}
	TargetFloor = Floor;
	if (Doors.IsLatched()) { StartMoving(Floor); }
	else { CloseDoors(); }
}

void ABSElevatorActor::OpenDoors()
{
	if (bMoving) { return; }
	GetWorldTimerManager().ClearTimer(CloseTimer);
	if (Doors.GetTravel01() >= 1.f)
	{
		GetWorldTimerManager().SetTimer(CloseTimer, this, &ABSElevatorActor::CloseDoors, FMath::Max(HoldOpenSeconds, 0.5f), false);
		return;
	}
	Doors.DriveTo(Doors.GetParams().MaxTravel, DoorSpeed);
	BSWorld::PlayCueAttached(this, HasGate() ? FName(TEXT("Gate_Creak")) : FName(TEXT("Locker_Open")), Cabin);
	SetActorTickEnabled(true);
}

void ABSElevatorActor::CloseDoors()
{
	if (bMoving || Doors.IsLatched()) { return; }
	if (IsDoorwayBlocked())
	{
		GetWorldTimerManager().SetTimer(CloseTimer, this, &ABSElevatorActor::CloseDoors, 1.f, false);
		return;
	}
	Doors.DriveTo(0.f, DoorSpeed);
	SetActorTickEnabled(true);
}

void ABSElevatorActor::Haunt()
{
	if (bMoving || !Doors.IsLatched()) { return; }
	bHaunted = true;
	CabinLight->SetVisibility(true);
	BSWorld::PlayCueAttached(this, TEXT("Elevator_Arrive"), Cabin);
	OpenDoors();
}

void ABSElevatorActor::StartMoving(int32 Floor)
{
	TargetFloor = Floor;
	bMoving = true;
	Speed = 0.f;
	BSWorld::PlayCueAttached(this, TEXT("Power_Up"), Cabin);
	BSWorld::MakeNoise(this, Cabin->GetComponentLocation(), BSElevatorTuning::NoiseLoudness, EBSNoiseType::Machine, this);
	SetActorTickEnabled(true);
}

void ABSElevatorActor::Arrive()
{
	bMoving = false;
	Speed = 0.f;
	CurrentFloor = TargetFloor;
	TargetFloor = INDEX_NONE;
	BSWorld::PlayCueAttached(this, TEXT("Elevator_Arrive"), Cabin);
	OnArrived.Broadcast(CurrentFloor);
	OpenDoors();
}

void ABSElevatorActor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!IsPowered() && !bHaunted)
	{
		Speed = 0.f;
		SetActorTickEnabled(false);
		return;
	}

	if (bMoving && FloorHeights.IsValidIndex(TargetFloor))
	{
		const float Offset = FloorHeights[TargetFloor] - CabinHeight;
		const float Brake = FMath::Sqrt(2.f * TravelAcceleration * FMath::Abs(Offset));
		Speed = FMath::Min3(Speed + TravelAcceleration * DeltaSeconds, TravelSpeed, FMath::Max(Brake, 4.f));
		const float Step = Speed * DeltaSeconds;
		if (Step >= FMath::Abs(Offset))
		{
			ApplyCabin(FloorHeights[TargetFloor]);
			Arrive();
		}
		else { ApplyCabin(CabinHeight + FMath::Sign(Offset) * Step); }
		return;
	}

	const bool bClosing = Doors.GetSpeed() < 0.f;
	if (bClosing && IsDoorwayBlocked())
	{
		OpenDoors();
		return;
	}
	const BSLogic::FDoorStep Result = Doors.Step(DeltaSeconds);
	if (Result.bMoved) { ApplyDoors(); }
	if (Result.bLatched)
	{
		BSWorld::PlayCueAttached(this, TEXT("Locker_Close"), Cabin);
		bHaunted = false;
		CabinLight->SetVisibility(IsPowered());
		if (TargetFloor != INDEX_NONE)
		{
			StartMoving(TargetFloor);
			return;
		}
	}
	if (!Doors.IsAwake())
	{
		SetActorTickEnabled(false);
		if (!Doors.IsLatched())
		{
			GetWorldTimerManager().SetTimer(CloseTimer, this, &ABSElevatorActor::CloseDoors, TargetFloor != INDEX_NONE ? 1.f : FMath::Max(HoldOpenSeconds, 0.5f), false);
		}
	}
}

void ABSElevatorActor::ApplyCabin(float Height)
{
	CabinHeight = Height;
	Cabin->SetRelativeLocation(FVector(0.0, 0.0, Height));
}

void ABSElevatorActor::ApplyDoors()
{
	const double Open = Doors.GetTravel();
	const double DoorY = CabinSize.Y * 0.5;
	PlaceDoors(LeftDoor, RightDoor, FVector(0.0, DoorY, 0.0), Open);
	for (int32 Floor = 0; Floor < Landings.Num(); ++Floor)
	{
		// Only the landing with the cabin behind it opens.
		const double Travel = Floor == CurrentFloor && !bMoving ? Open : 0.0;
		const FVector Center(0.0, DoorY + DoorGap, FloorHeights[Floor]);
		PlaceDoors(Landings[Floor].Left.Get(), Landings[Floor].Right.Get(), Center, Travel);
	}
}

void ABSElevatorActor::PlaceDoors(UStaticMeshComponent* Left, UStaticMeshComponent* Right, const FVector& Center, double Travel) const
{
	if (HasGate())
	{
		if (!Left) { return; }
		const double Fold = FMath::Lerp(1.0, static_cast<double>(GateFoldedScale), Travel / FMath::Max(Doors.GetParams().MaxTravel, 1.f));
		Left->SetRelativeTransform(FTransform(FQuat::Identity, Center - FVector(PanelWidth, 0.0, 0.0), FVector(Fold, 1.0, 1.0)));
		return;
	}
	if (Left) { Left->SetRelativeLocationAndRotation(Center - FVector(Travel, 0.0, 0.0), FRotator(0.0, 180.0, 0.0)); }
	if (Right) { Right->SetRelativeLocationAndRotation(Center + FVector(Travel, 0.0, 0.0), FRotator::ZeroRotator); }
}

bool ABSElevatorActor::IsDoorwayBlocked() const
{
	const FTransform& Frame = Cabin->GetComponentTransform();
	const FVector Center = Frame.TransformPosition(FVector(0.0, CabinSize.Y * 0.5 + DoorGap * 0.5, 100.0));
	const FCollisionShape Shape = FCollisionShape::MakeBox(FVector(FMath::Max(Doors.GetTravel(), 1.f), DoorGap * 0.5 + 8.0, 90.0));
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_Pawn);
	Objects.AddObjectTypesToQuery(ECC_PhysicsBody);
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(BSElevatorDoor), false, this);
	return GetWorld()->OverlapAnyTestByObjectType(Center, Frame.GetRotation(), Objects, Shape, Params);
}

int32 ABSElevatorActor::AimedButton(const APawn* User) const
{
	if (!User) { return INDEX_NONE; }
	const FVector Start = User->GetPawnViewLocation();
	const FVector Direction = User->GetViewRotation().Vector();
	int32 Best = INDEX_NONE;
	double BestDot = FMath::Cos(FMath::DegreesToRadians(BSElevatorTuning::AimDegrees));
	for (int32 Index = 0; Index < ButtonZones.Num(); ++Index)
	{
		const FVector Offset = ButtonZones[Index]->GetComponentLocation() - Start;
		const double Dot = FVector::DotProduct(Offset.GetSafeNormal(), Direction);
		if (Offset.SizeSquared() < FMath::Square(260.0) && Dot > BestDot)
		{
			Best = Index;
			BestDot = Dot;
		}
	}
	return Best;
}

bool ABSElevatorActor::CanInteract_Implementation(APawn* InstigatorPawn) const
{
	return !bMoving && AimedButton(InstigatorPawn) != INDEX_NONE && Super::CanInteract_Implementation(InstigatorPawn);
}

FName ABSElevatorActor::ResolvePromptKey(const APawn* InstigatorPawn) const
{
	return AimedButton(InstigatorPawn) == FloorHeights.Num() ? FName(TEXT("Prompt_ElevatorGo")) : FName(TEXT("Prompt_ElevatorCall"));
}

void ABSElevatorActor::BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit)
{
	const int32 Button = AimedButton(InstigatorPawn);
	if (Button == INDEX_NONE) { return; }
	BSWorld::PlayCueAttached(this, TEXT("Flashlight_Click"), ButtonZones[Button]);
	if (!IsPowered()) { return; }
	const bool bPanel = Button == FloorHeights.Num();
	// The panel has one button: the next landing, from the top one back to the first.
	CallToFloor(bPanel ? (CurrentFloor + 1) % FMath::Max(FloorHeights.Num(), 1) : Button);
}

bool ABSElevatorActor::GetHandTarget_Implementation(FTransform& OutTransform) const
{
	const int32 Button = AimedButton(BSWorld::GetPlayer(this));
	if (Button == INDEX_NONE) { return false; }
	const FVector Outward = Button == FloorHeights.Num() ? -GetActorRightVector() : GetActorRightVector();
	OutTransform = FTransform((-Outward).Rotation(), ButtonZones[Button]->GetComponentLocation() + Outward * 3.0);
	return true;
}

void ABSElevatorActor::CaptureState_Implementation(FBSActorState& OutState) const
{
	// A running journey counts as finished, so the passenger never loads between two floors.
	const bool bPassenger = bMoving && IsPlayerInside();
	BSState::SetInt(OutState, TEXT("Floor"), bPassenger ? TargetFloor : CurrentFloor);
	BSState::SetBool(OutState, TEXT("Open"), bPassenger || !Doors.IsLatched());
}

void ABSElevatorActor::RestoreState_Implementation(const FBSActorState& State)
{
	GetWorldTimerManager().ClearTimer(CloseTimer);
	bMoving = false;
	bHaunted = false;
	TargetFloor = INDEX_NONE;
	CurrentFloor = FMath::Clamp(BSState::GetInt(State, TEXT("Floor"), CurrentFloor), 0, FMath::Max(FloorHeights.Num() - 1, 0));
	if (FloorHeights.IsValidIndex(CurrentFloor)) { ApplyCabin(FloorHeights[CurrentFloor]); }
	const bool bOpen = BSState::GetBool(State, TEXT("Open"), false);
	Doors.Place(bOpen ? Doors.GetParams().MaxTravel : 0.f);
	ApplyDoors();
	if (bOpen && !IsPlayerInside())
	{
		GetWorldTimerManager().SetTimer(CloseTimer, this, &ABSElevatorActor::CloseDoors, FMath::Max(HoldOpenSeconds, 0.5f), false);
	}
}

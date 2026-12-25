#include "Environment/BSVehicleActor.h"

#include "Algo/BinarySearch.h"
#include "CollisionQueryParams.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Environment/BSExposureSubsystem.h"
#include "Interaction/BSPickupActor.h"
#include "Interaction/BSWorldHelpers.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Player/BSPlayerCharacter.h"
#include "TimerManager.h"

namespace BSVehicleTuning
{
	constexpr int32 SamplesPerSegment = 32;
	constexpr float WheelbaseHalf = 125.f;
	constexpr float SteeringRatio = 15.f;
	constexpr float TrunkAngle = 72.f;
	constexpr float DoorAngle = 66.f;
	constexpr float DashLumens = 3.f;
	const FName WiperParameter(TEXT("WiperPhase"));
	/** M_Glass: 1 keeps the swept arc free of drops. */
	const FName ClearParameter(TEXT("WiperClear"));
}

ABSVehicleActor::ABSVehicleActor()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(SceneRoot);
	BodyRoot = CreateDefaultSubobject<USceneComponent>(TEXT("BodyRoot"));
	BodyRoot->SetupAttachment(SceneRoot);

	const auto MakePart = [this](const TCHAR* Name)
	{
		UStaticMeshComponent* Part = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Part->SetupAttachment(BodyRoot);
		Part->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
		Part->SetCanEverAffectNavigation(false);
		return Part;
	};
	BodyComponent = MakePart(TEXT("Body"));
	BodyComponent->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
	BodyComponent->SetCanEverAffectNavigation(true);
	WindshieldComponent = MakePart(TEXT("Windshield"));
	WheelComponent = MakePart(TEXT("SteeringWheel"));
	WiperLeft = MakePart(TEXT("WiperLeft"));
	WiperRight = MakePart(TEXT("WiperRight"));
	NeedleComponent = MakePart(TEXT("SpeedNeedle"));
	DoorComponent = MakePart(TEXT("DriverDoor"));
	TrunkComponent = MakePart(TEXT("TrunkLid"));

	SeatPoint = CreateDefaultSubobject<USceneComponent>(TEXT("Seat"));
	SeatPoint->SetupAttachment(BodyRoot);

	const auto MakeZone = [this](const TCHAR* Name, const FVector& HalfSize)
	{
		UBoxComponent* Zone = CreateDefaultSubobject<UBoxComponent>(Name);
		Zone->SetupAttachment(BodyRoot);
		Zone->SetBoxExtent(HalfSize);
		Zone->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		Zone->SetCollisionObjectType(ECC_WorldDynamic);
		Zone->SetCollisionResponseToAllChannels(ECR_Ignore);
		Zone->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		Zone->SetGenerateOverlapEvents(false);
		Zone->SetCanEverAffectNavigation(false);
		return Zone;
	};
	DoorZone = MakeZone(TEXT("DoorZone"), FVector(48.0, 9.0, 48.0));
	TrunkZone = MakeZone(TEXT("TrunkZone"), FVector(45.0, 62.0, 26.0));
	RadioZone = MakeZone(TEXT("RadioZone"), FVector(7.0, 12.0, 7.0));

	const auto MakeHeadlight = [this](const TCHAR* Name)
	{
		USpotLightComponent* Lamp = CreateDefaultSubobject<USpotLightComponent>(Name);
		Lamp->SetupAttachment(BodyRoot);
		Lamp->SetRelativeRotation(FRotator(-2.5, 0.0, 0.0));
		Lamp->SetIntensityUnits(ELightUnits::Lumens);
		Lamp->SetInnerConeAngle(9.f);
		Lamp->SetOuterConeAngle(31.f);
		Lamp->SetAttenuationRadius(6500.f);
		Lamp->SetSourceRadius(7.f);
		Lamp->SetUseTemperature(true);
		Lamp->SetVolumetricScatteringIntensity(0.8f);
		return Lamp;
	};
	HeadlightLeft = MakeHeadlight(TEXT("HeadlightLeft"));
	HeadlightRight = MakeHeadlight(TEXT("HeadlightRight"));

	DashLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("DashLight"));
	DashLight->SetupAttachment(BodyRoot);
	DashLight->SetIntensityUnits(ELightUnits::Lumens);
	DashLight->SetIntensity(BSVehicleTuning::DashLumens);
	DashLight->SetAttenuationRadius(110.f);
	DashLight->SetUseTemperature(true);
	DashLight->SetTemperature(2200.f);
	DashLight->SetCastShadows(false);
}

FTransform ABSVehicleActor::PartTransform(FName Socket, const FVector& Offset, const FRotator& Rotation) const
{
	if (BodyComponent->DoesSocketExist(Socket)) { return BodyComponent->GetSocketTransform(Socket, RTS_Component); }
	return FTransform(Rotation, Offset);
}

void ABSVehicleActor::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(BodyComponent, Mesh);
	BSWorld::ApplyMesh(WindshieldComponent, WindshieldMesh);
	BSWorld::ApplyMesh(WheelComponent, SteeringWheelMesh);
	BSWorld::ApplyMesh(WiperLeft, WiperMesh);
	BSWorld::ApplyMesh(WiperRight, WiperMesh);
	BSWorld::ApplyMesh(NeedleComponent, NeedleMesh);
	BSWorld::ApplyMesh(DoorComponent, DoorMesh);
	BSWorld::ApplyMesh(TrunkComponent, TrunkMesh);

	const FVector LeftLamp(HeadlightOffset.X, -HeadlightOffset.Y, HeadlightOffset.Z);
	SeatPoint->SetRelativeTransform(PartTransform(TEXT("Seat"), SeatOffset));
	WheelComponent->SetRelativeTransform(PartTransform(TEXT("SteeringWheel"), SteeringWheelOffset, SteeringWheelRotation));
	WiperLeft->SetRelativeTransform(PartTransform(TEXT("Wiper_L"), WiperLeftOffset, WiperRotation));
	WiperRight->SetRelativeTransform(PartTransform(TEXT("Wiper_R"), WiperRightOffset, WiperRotation));
	NeedleComponent->SetRelativeTransform(PartTransform(TEXT("SpeedNeedle"), NeedleOffset, NeedleRotation));
	DoorComponent->SetRelativeTransform(PartTransform(TEXT("Door"), DoorOffset));
	TrunkComponent->SetRelativeTransform(PartTransform(TEXT("Trunk"), TrunkOffset));
	HeadlightRight->SetRelativeLocation(PartTransform(TEXT("Headlight_R"), HeadlightOffset).GetLocation());
	HeadlightLeft->SetRelativeLocation(PartTransform(TEXT("Headlight_L"), LeftLamp).GetLocation());
	DashLight->SetRelativeLocation(NeedleComponent->GetRelativeLocation() + FVector(-14.0, 0.0, 6.0));

	DoorZone->SetRelativeLocation(DoorComponent->GetRelativeLocation() + FVector(-52.0, 0.0, 40.0));
	TrunkZone->SetRelativeLocation(TrunkComponent->GetRelativeLocation() + FVector(-46.0, 0.0, -20.0));
	RadioZone->SetRelativeLocation(PartTransform(TEXT("Radio"), RadioOffset).GetLocation());
	SetHeadlights(bHeadlightsOn);
}

void ABSVehicleActor::BeginPlay()
{
	Super::BeginPlay();
	DashLight->SetIntensity(BSVehicleTuning::DashLumens * UBSExposureSubsystem::DarkScale(this));
	FinalTransform = GetActorTransform();
	WiperLeftBase = WiperLeft->GetRelativeTransform();
	WiperRightBase = WiperRight->GetRelativeTransform();
	WheelBase = WheelComponent->GetRelativeTransform();
	NeedleBase = NeedleComponent->GetRelativeTransform();

	BSLogic::FDoorParams Params;
	Params.MaxTravel = BSVehicleTuning::DoorAngle;
	Params.DriveAcceleration = 500.f;
	DoorModel.Configure(Params);
	Params.MaxTravel = BSVehicleTuning::TrunkAngle;
	Params.DriveAcceleration = 220.f;
	TrunkModel.Configure(Params);

	TArray<float> Unused;
	BSWorld::CollectScalarMaterials(BodyComponent, BSVehicleTuning::WiperParameter, WiperMaterials, Unused);
	BSWorld::CollectScalarMaterials(WindshieldComponent, BSVehicleTuning::WiperParameter, WiperMaterials, Unused);
	BSWorld::CollectScalarMaterials(BodyComponent, BSVehicleTuning::ClearParameter, ClearMaterials, Unused);
	BSWorld::CollectScalarMaterials(WindshieldComponent, BSVehicleTuning::ClearParameter, ClearMaterials, Unused);
	GatherTrunkContents();
	UpdateInstruments(0.f);

	// Coming back to a checkpoint after the arrival finds the car standing.
	if (bDriveIn && !BSWorld::HasStoryFlag(this, BSFlags::CarStopped) && !BSWorld::HasStoryFlag(this, BSFlags::LeftCar))
	{
		BuildPath();
		Phase = EPhase::Waiting;
		SetActorTransform(EvaluatePath(0.f), false, nullptr, ETeleportType::TeleportPhysics);
		if (bAutoStart) { GetWorldTimerManager().SetTimer(StartTimer, this, &ABSVehicleActor::TryStartDrive, 0.05f, true, 0.f); }
	}
	else if (bDriveIn)
	{
		Phase = EPhase::Stopped;
		bPlayerLeft = true;
	}
}

void ABSVehicleActor::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	StopEngine(0.f);
	if (UAudioComponent* Sound = RadioSound.Get()) { Sound->Stop(); }
	Super::EndPlay(EndPlayReason);
}

void ABSVehicleActor::GatherTrunkContents()
{
	const FBox Inside = TrunkZone->Bounds.GetBox().ExpandBy(FVector(10.0, 10.0, 25.0));
	for (TActorIterator<ABSItemActorBase> It(GetWorld()); It; ++It)
	{
		if (!Inside.IsInsideOrOn(It->GetActorLocation())) { continue; }
		It->AttachToComponent(BodyRoot, FAttachmentTransformRules::KeepWorldTransform);
		TrunkContents.Add(*It);
	}
	SetTrunkContentsReachable(false);
}

void ABSVehicleActor::SetTrunkContentsReachable(bool bReachable)
{
	for (AActor* Item : TrunkContents)
	{
		// Things already taken stay hidden and out of reach.
		if (IsValid(Item) && !Item->IsHidden()) { Item->SetActorEnableCollision(bReachable); }
	}
}

void ABSVehicleActor::BuildPath()
{
	Path.Reset();
	if (PathPoints.IsEmpty())
	{
		Path.AddPoint(0.f, FVector(-FMath::Max(DriveDistance, 1000.f), 0.0, 0.0));
		Path.AddPoint(1.f, FVector(-FMath::Max(DriveDistance, 1000.f) * 0.5, 0.0, 0.0));
	}
	else
	{
		for (int32 Index = 0; Index < PathPoints.Num(); ++Index) { Path.AddPoint(static_cast<float>(Index), PathPoints[Index]); }
		// A last way point straight behind the stop makes the car arrive aligned.
		if (PathPoints.Last().X < -900.0) { Path.AddPoint(static_cast<float>(PathPoints.Num()), FVector(-450.0, 0.0, PathPoints.Last().Z * 0.1)); }
	}
	Path.AddPoint(static_cast<float>(Path.Points.Num()), FVector::ZeroVector);
	for (FInterpCurvePoint<FVector>& Point : Path.Points) { Point.InterpMode = CIM_CurveAuto; }
	Path.AutoSetTangents(0.f, false);

	const int32 Samples = (Path.Points.Num() - 1) * BSVehicleTuning::SamplesPerSegment;
	PathLengths.Reset(Samples + 1);
	PathLengths.Add(0.f);
	FVector Previous = Path.Points[0].OutVal;
	for (int32 Sample = 1; Sample <= Samples; ++Sample)
	{
		const FVector Position = Path.Eval(static_cast<float>(Sample) / BSVehicleTuning::SamplesPerSegment, FVector::ZeroVector);
		PathLengths.Add(PathLengths.Last() + static_cast<float>(FVector::Dist(Previous, Position)));
		Previous = Position;
	}
	PathLength = PathLengths.Last();
}

FTransform ABSVehicleActor::EvaluatePath(float Distance) const
{
	if (Distance >= PathLength || PathLengths.Num() < 2) { return FinalTransform; }
	const int32 Upper = FMath::Clamp(Algo::UpperBound(PathLengths, Distance), 1, PathLengths.Num() - 1);
	const float Span = FMath::Max(PathLengths[Upper] - PathLengths[Upper - 1], 0.001f);
	const float Parameter = (static_cast<float>(Upper - 1) + (Distance - PathLengths[Upper - 1]) / Span) / BSVehicleTuning::SamplesPerSegment;
	const FVector Position = Path.Eval(Parameter, FVector::ZeroVector);
	FVector Heading = Path.EvalDerivative(Parameter, FVector::ForwardVector);
	Heading.Z = 0.0;
	return FTransform(Heading.IsNearlyZero() ? FRotator::ZeroRotator : Heading.Rotation(), Position) * FinalTransform;
}

void ABSVehicleActor::FollowGround(FTransform& Place, float DeltaSeconds)
{
	FCollisionQueryParams Params(SCENE_QUERY_STAT(BSVehicleGround), false, this);
	if (const AActor* Player = BSWorld::GetPlayer(this)) { Params.AddIgnoredActor(Player); }
	for (AActor* Item : TrunkContents) { Params.AddIgnoredActor(Item); }
	const auto Probe = [this, &Place, &Params](double Forward, double& OutHeight)
	{
		const FVector Above = Place.TransformPosition(FVector(Forward, 0.0, 250.0));
		FHitResult Ground;
		if (!GetWorld()->LineTraceSingleByChannel(Ground, Above, Above - FVector(0.0, 0.0, 1500.0), ECC_WorldStatic, Params)) { return false; }
		OutHeight = Ground.ImpactPoint.Z;
		return true;
	};
	double Front = 0.0;
	double Rear = 0.0;
	if (!Probe(BSVehicleTuning::WheelbaseHalf, Front) || !Probe(-BSVehicleTuning::WheelbaseHalf, Rear)) { return; }

	const float Height = static_cast<float>((Front + Rear) * 0.5);
	const float Pitch = static_cast<float>(FMath::RadiansToDegrees(FMath::Atan2(Front - Rear, 2.0 * BSVehicleTuning::WheelbaseHalf)));
	if (!bGroundValid)
	{
		GroundHeight = Height;
		GroundPitch = Pitch;
		bGroundValid = true;
	}
	GroundHeight = FMath::FInterpTo(GroundHeight, Height, DeltaSeconds, 14.f);
	GroundPitch = FMath::FInterpTo(GroundPitch, Pitch, DeltaSeconds, 8.f);

	// Blend into the authored place so the car ends exactly where the map puts it.
	const float Authored = FMath::Clamp(1.f - (PathLength - Travelled) / 600.f, 0.f, 1.f);
	FVector Location = Place.GetLocation();
	Location.Z = FMath::Lerp(static_cast<double>(GroundHeight), Location.Z, static_cast<double>(Authored));
	const FRotator Level = Place.Rotator();
	Place.SetLocation(Location);
	Place.SetRotation(FQuat(FRotator(FMath::Lerp(static_cast<double>(GroundPitch), Level.Pitch, static_cast<double>(Authored)), Level.Yaw, Level.Roll)));
}

void ABSVehicleActor::TryStartDrive()
{
	if (BSWorld::GetPlayer(this)) { StartDrive(); }
}

void ABSVehicleActor::StartDrive()
{
	ABSPlayerCharacter* Player = BSWorld::GetPlayer(this);
	if (Phase != EPhase::Waiting || !Player) { return; }
	GetWorldTimerManager().ClearTimer(StartTimer);
	Phase = EPhase::Driving;
	Travelled = 0.f;
	Speed = CruiseKmh / 0.036f;
	NeedleSpeed = Speed;
	Player->SetSeated(true, SeatPoint);
	EngineSound = BSWorld::PlayCueAttached(this, TEXT("Car_Engine"), BodyRoot);
	if (EngineSound.IsValid()) { EngineBaseVolume = EngineSound->VolumeMultiplier; }
	SetWipers(true);
	SetRadio(true);
	RefreshTick();
}

void ABSVehicleActor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Phase == EPhase::Driving) { UpdateDrive(DeltaSeconds); }
	UpdateWipers(DeltaSeconds);
	UpdateInstruments(DeltaSeconds);
	UpdateBody(DeltaSeconds);

	if (DoorModel.IsAwake())
	{
		const BSLogic::FDoorStep Step = DoorModel.Step(DeltaSeconds);
		DoorComponent->SetRelativeRotation(PartTransform(TEXT("Door"), DoorOffset).GetRotation() * FQuat(FRotator(0.0, DoorModel.GetTravel(), 0.0)));
		if (Step.bLatched) { BSWorld::PlayCueAttached(this, TEXT("Car_Door"), DoorComponent); }
	}
	if (TrunkModel.IsAwake())
	{
		TrunkModel.Step(DeltaSeconds);
		ApplyTrunk();
	}
	RefreshTick();
}

void ABSVehicleActor::RefreshTick()
{
	const bool bBodySettled = FMath::IsNearlyZero(BodyPitch, 0.01f) && NeedleSpeed < 1.f;
	const bool bParked = !bWipersOn && FMath::IsNearlyZero(WiperPhase);
	SetActorTickEnabled(Phase == EPhase::Driving || !bParked || !bBodySettled || DoorModel.IsAwake() || TrunkModel.IsAwake());
}

void ABSVehicleActor::UpdateDrive(float DeltaSeconds)
{
	const float Remaining = PathLength - Travelled;
	const float Cruise = CruiseKmh / 0.036f;
	const float Allowed = FMath::Min(Cruise, FMath::Sqrt(FMath::Max(0.f, 2.f * BrakeDeceleration * Remaining)));
	const float Before = Speed;
	Speed = FMath::FInterpConstantTo(Speed, Allowed, DeltaSeconds, BrakeDeceleration * 1.5f);
	Acceleration = DeltaSeconds > 0.f ? (Speed - Before) / DeltaSeconds : 0.f;
	Travelled += Speed * DeltaSeconds;
	if (PathLength - Travelled < 1.f || (Speed < 4.f && Remaining < 50.f))
	{
		FinishDrive();
		return;
	}

	FTransform Place = EvaluatePath(Travelled);
	const double Ahead = EvaluatePath(Travelled + 300.f).Rotator().Yaw;
	const float Turn = static_cast<float>(FRotator::NormalizeAxis(Ahead - Place.Rotator().Yaw));
	SteerAngle = FMath::FInterpTo(SteerAngle, FMath::Clamp(Turn * BSVehicleTuning::SteeringRatio * 0.8f, -200.f, 200.f), DeltaSeconds, 5.f);
	FollowGround(Place, DeltaSeconds);
	SetActorLocationAndRotation(Place.GetLocation(), Place.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics);

	if (UAudioComponent* Sound = EngineSound.Get())
	{
		const float Load = FMath::Clamp(Speed / Cruise, 0.f, 1.f);
		Sound->SetPitchMultiplier(FMath::Lerp(0.72f, 1.05f, Load));
		Sound->SetVolumeMultiplier(EngineBaseVolume * FMath::Lerp(0.65f, 1.f, Load));
	}
}

void ABSVehicleActor::FinishDrive()
{
	Phase = EPhase::Stopped;
	Speed = 0.f;
	Acceleration = 0.f;
	SetActorTransform(FinalTransform, false, nullptr, ETeleportType::TeleportPhysics);
	// The nose dives when the wheels stop.
	BodyPitch = -1.6f;
	BSWorld::PlayCueAttached(this, TEXT("Car_Stop"), BodyRoot);
	StopEngine(0.8f);
	if (bRadioOn)
	{
		if (UAudioComponent* Sound = RadioSound.Get()) { Sound->FadeOut(0.4f, 0.f); }
		RadioSound = BSWorld::PlayCueAttached(this, TEXT("Radio_Static"), RadioZone);
	}
	BSWorld::SetStoryFlag(this, BSFlags::CarStopped);
	OnStopped.Broadcast();
}

void ABSVehicleActor::StopEngine(float FadeSeconds)
{
	if (UAudioComponent* Sound = EngineSound.Get())
	{
		if (FadeSeconds > 0.f) { Sound->FadeOut(FadeSeconds, 0.f); } else { Sound->Stop(); }
	}
	EngineSound = nullptr;
}

void ABSVehicleActor::UpdateWipers(float DeltaSeconds)
{
	if (!bWipersOn && WiperPhase <= 0.f) { return; }
	const float Before = WiperPhase;
	WiperPhase += DeltaSeconds / FMath::Max(WiperPeriod, 0.2f);
	const bool bTurned = Before < 0.5f && WiperPhase >= 0.5f;
	const bool bWrapped = WiperPhase >= 1.f;
	if (bWrapped) { WiperPhase = bWipersOn ? FMath::Fmod(WiperPhase, 1.f) : 0.f; }
	if ((bTurned || bWrapped) && bWipersOn) { BSWorld::PlayCueAttached(this, TEXT("Wiper"), WiperLeft); }

	// One cycle is out and back: 0 parked, 0.5 fully out.
	const double Angle = FMath::DegreesToRadians(WiperSweep) * (0.5 - 0.5 * FMath::Cos(WiperPhase * UE_DOUBLE_TWO_PI));
	const FQuat Sweep(FVector::XAxisVector, Angle);
	WiperLeft->SetRelativeRotation(WiperLeftBase.GetRotation() * Sweep);
	WiperRight->SetRelativeRotation(WiperRightBase.GetRotation() * Sweep);
	for (UMaterialInstanceDynamic* Material : WiperMaterials) { Material->SetScalarParameterValue(BSVehicleTuning::WiperParameter, WiperPhase); }
}

void ABSVehicleActor::UpdateInstruments(float DeltaSeconds)
{
	NeedleSpeed = DeltaSeconds > 0.f ? FMath::FInterpTo(NeedleSpeed, Speed, DeltaSeconds, 5.f) : Speed;
	const float Dial = FMath::Clamp(NeedleSpeed * 0.036f / FMath::Max(MaxDialKmh, 1.f), 0.f, 1.f);
	const double NeedleAngle = FMath::DegreesToRadians(FMath::Lerp(NeedleMinAngle, NeedleMaxAngle, Dial));
	NeedleComponent->SetRelativeRotation(NeedleBase.GetRotation() * FQuat(FVector::XAxisVector, NeedleAngle));
	WheelComponent->SetRelativeRotation(WheelBase.GetRotation() * FQuat(FVector::XAxisVector, static_cast<double>(FMath::DegreesToRadians(SteerAngle))));
}

void ABSVehicleActor::UpdateBody(float DeltaSeconds)
{
	RoadTime += DeltaSeconds;
	const float Road = FMath::Clamp(Speed / 1200.f, 0.f, 1.f);
	const float Dive = Phase == EPhase::Driving ? FMath::Clamp(Acceleration * 0.004f, -1.6f, 0.8f) : 0.f;
	BodyPitch = FMath::FInterpTo(BodyPitch, Dive, DeltaSeconds, 3.5f);
	const FRotator Sway(BodyPitch + FMath::PerlinNoise1D(RoadTime * 2.3f) * 0.35f * Road, 0.0, FMath::PerlinNoise1D(RoadTime * 1.7f + 40.f) * 0.5f * Road - SteerAngle * 0.004f);
	BodyRoot->SetRelativeLocationAndRotation(FVector(0.0, 0.0, FMath::PerlinNoise1D(RoadTime * 4.1f + 90.f) * 1.1f * Road), Sway);
}

void ABSVehicleActor::SetWipers(bool bOn)
{
	bWipersOn = bOn;
	for (UMaterialInstanceDynamic* Material : ClearMaterials) { Material->SetScalarParameterValue(BSVehicleTuning::ClearParameter, bOn ? 1.f : 0.f); }
	RefreshTick();
}

void ABSVehicleActor::SetHeadlights(bool bOn)
{
	bHeadlightsOn = bOn;
	const float Lumens = UBSExposureSubsystem::IfDefault(HeadlightLumens, GetDefault<ABSVehicleActor>()->HeadlightLumens, UBSExposureSubsystem::DarkScale(this));
	for (USpotLightComponent* Lamp : { HeadlightLeft.Get(), HeadlightRight.Get() })
	{
		Lamp->SetIntensity(Lumens);
		Lamp->SetTemperature(HeadlightTemperature);
		Lamp->SetVisibility(bOn);
	}
}

void ABSVehicleActor::SetRadio(bool bOn)
{
	if (bRadioOn == bOn) { return; }
	bRadioOn = bOn;
	if (UAudioComponent* Sound = RadioSound.Get()) { Sound->FadeOut(0.1f, 0.f); }
	RadioSound = bOn ? BSWorld::PlayCueAttached(this, Phase == EPhase::Driving ? RadioCue : FName(TEXT("Radio_Static")), RadioZone) : nullptr;
}

bool ABSVehicleActor::IsPlayerSeated(const APawn* User) const
{
	const ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(User);
	return Player && Player->IsSeated();
}

ABSVehicleActor::EZone ABSVehicleActor::ResolveZone(const APawn* User) const
{
	if (!User) { return EZone::None; }
	const FVector Start = User->GetPawnViewLocation();
	const FVector End = Start + User->GetViewRotation().Vector() * 230.0;
	const bool bInside = IsPlayerSeated(User);
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(BSVehicleZone), false);

	EZone Best = EZone::None;
	float BestDistance = TNumericLimits<float>::Max();
	const auto Test = [&](UBoxComponent* Box, EZone Zone, bool bAvailable)
	{
		FHitResult Hit;
		if (bAvailable && Box->LineTraceComponent(Hit, Start, End, Params) && Hit.Distance < BestDistance)
		{
			Best = Zone;
			BestDistance = Hit.Distance;
		}
	};
	Test(DoorZone, EZone::Door, bInside && Phase == EPhase::Stopped);
	Test(RadioZone, EZone::Radio, bInside);
	const bool bHasTrunk = TrunkComponent->GetStaticMesh() || !TrunkContents.IsEmpty();
	Test(TrunkZone, EZone::Trunk, bHasTrunk && !bInside && Phase != EPhase::Driving && TrunkModel.IsLatched());
	return Best;
}

bool ABSVehicleActor::CanInteract_Implementation(APawn* InstigatorPawn) const
{
	return ResolveZone(InstigatorPawn) != EZone::None;
}

FName ABSVehicleActor::ResolvePromptKey(const APawn* InstigatorPawn) const
{
	switch (ResolveZone(InstigatorPawn))
	{
	case EZone::Door: return TEXT("Prompt_LeaveCar");
	case EZone::Trunk: return TEXT("Prompt_OpenTrunk");
	case EZone::Radio: return bRadioOn ? TEXT("Prompt_RadioOff") : TEXT("Prompt_RadioOn");
	default: return NAME_None;
	}
}

void ABSVehicleActor::BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit)
{
	switch (ResolveZone(InstigatorPawn))
	{
	case EZone::Door: LeaveCar(InstigatorPawn); break;
	case EZone::Trunk: OpenTrunk(); break;
	case EZone::Radio:
		BSWorld::PlayCueAttached(this, TEXT("Flashlight_Click"), RadioZone);
		SetRadio(!bRadioOn);
		break;
	default: break;
	}
}

void ABSVehicleActor::LeaveCar(APawn* User)
{
	ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(User);
	if (!Player || Phase != EPhase::Stopped) { return; }
	BSWorld::PlayCueAttached(this, TEXT("Car_Door"), DoorComponent);
	DoorModel.DriveTo(BSVehicleTuning::DoorAngle * 0.95f, 150.f);
	GetWorldTimerManager().SetTimer(DoorTimer, this, &ABSVehicleActor::CloseDoor, 2.2f, false);
	SetRadio(false);
	SetWipers(false);

	Player->SetSeated(false, nullptr);
	const FVector Floor = GetActorTransform().TransformPosition(ExitOffset);
	const FVector Standing = Floor + FVector(0.0, 0.0, Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 6.0);
	Player->TeleportTo(Standing, Player->GetActorRotation());

	bPlayerLeft = true;
	BSWorld::SetStoryFlag(this, BSFlags::LeftCar);
	OnPlayerLeft.Broadcast();
	RefreshTick();
}

void ABSVehicleActor::CloseDoor()
{
	DoorModel.DriveTo(0.f, 190.f);
	RefreshTick();
}

void ABSVehicleActor::OpenTrunk()
{
	if (!TrunkModel.IsLatched()) { return; }
	BSWorld::PlayCueAttached(this, TEXT("Car_Trunk"), TrunkComponent);
	BSWorld::MakeNoise(this, TrunkComponent->GetComponentLocation(), 0.3f, EBSNoiseType::Door, this);
	TrunkModel.DriveTo(BSVehicleTuning::TrunkAngle * 0.96f, 85.f);
	ApplyTrunk();
	SetTrunkContentsReachable(true);
	RefreshTick();
	OnTrunkOpened.Broadcast();
}

void ABSVehicleActor::ApplyTrunk()
{
	// The lid lies towards -X of its hinge, so it rises with negative pitch.
	TrunkComponent->SetRelativeRotation(PartTransform(TEXT("Trunk"), TrunkOffset).GetRotation() * FQuat(FRotator(-TrunkModel.GetTravel(), 0.0, 0.0)));
	const bool bClosed = TrunkModel.IsLatched() && !TrunkModel.IsAwake();
	TrunkZone->SetCollisionEnabled(bClosed ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
	// The body's simple collision fills the boot; let the interaction trace through once it is open.
	BodyComponent->SetCollisionResponseToChannel(ECC_Visibility, bClosed ? ECR_Block : ECR_Ignore);
}

bool ABSVehicleActor::GetHandTarget_Implementation(FTransform& OutTransform) const
{
	const APawn* User = BSWorld::GetPlayer(this);
	const UBoxComponent* Box = nullptr;
	switch (ResolveZone(User))
	{
	case EZone::Door: Box = DoorZone; break;
	case EZone::Trunk: Box = TrunkZone; break;
	case EZone::Radio: Box = RadioZone; break;
	default: return false;
	}
	OutTransform = FTransform(User->GetViewRotation(), Box->GetComponentLocation());
	return true;
}

void ABSVehicleActor::CaptureState_Implementation(FBSActorState& OutState) const
{
	BSState::SetBool(OutState, TEXT("Stopped"), Phase == EPhase::Stopped);
	BSState::SetBool(OutState, TEXT("Left"), bPlayerLeft);
	BSState::SetBool(OutState, TEXT("Trunk"), !TrunkModel.IsLatched());
	BSState::SetBool(OutState, TEXT("Headlights"), bHeadlightsOn);
}

void ABSVehicleActor::RestoreState_Implementation(const FBSActorState& State)
{
	SetHeadlights(BSState::GetBool(State, TEXT("Headlights"), bHeadlightsOn));
	if (BSState::GetBool(State, TEXT("Stopped"), false))
	{
		GetWorldTimerManager().ClearTimer(StartTimer);
		StopEngine(0.f);
		SetRadio(false);
		Phase = EPhase::Stopped;
		Speed = 0.f;
		bWipersOn = false;
		SetActorTransform(FinalTransform, false, nullptr, ETeleportType::TeleportPhysics);
		bPlayerLeft = BSState::GetBool(State, TEXT("Left"), true);
		ABSPlayerCharacter* Player = BSWorld::GetPlayer(this);
		if (Player && Player->IsSeated() == bPlayerLeft) { Player->SetSeated(!bPlayerLeft, bPlayerLeft ? nullptr : SeatPoint.Get()); }
	}
	if (BSState::GetBool(State, TEXT("Trunk"), false))
	{
		TrunkModel.Place(BSVehicleTuning::TrunkAngle * 0.96f);
		ApplyTrunk();
		SetTrunkContentsReachable(true);
	}
	RefreshTick();
}

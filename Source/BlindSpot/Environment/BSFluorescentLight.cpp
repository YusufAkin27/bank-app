#include "Environment/BSFluorescentLight.h"

#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Environment/BSPowerSubsystem.h"
#include "Interaction/BSWorldHelpers.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/Crc.h"
#include "TimerManager.h"

static_assert(static_cast<uint8>(EBSFlickerMode::Broken) == static_cast<uint8>(BSLogic::EFlickerMode::Broken));

ABSFluorescentLight::ABSFluorescentLight()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(SceneRoot);
	SwingPivot = CreateDefaultSubobject<USceneComponent>(TEXT("SwingPivot"));
	SwingPivot->SetupAttachment(SceneRoot);

	MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	MeshComponent->SetupAttachment(SwingPivot);
	MeshComponent->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	MeshComponent->SetCanEverAffectNavigation(false);
	// Its own light must not be caught by the housing.
	MeshComponent->SetCastShadow(false);

	TubeLight = CreateDefaultSubobject<URectLightComponent>(TEXT("TubeLight"));
	TubeLight->SetupAttachment(SwingPivot);
	TubeLight->SetRelativeRotation(FRotator(-90.0, 0.0, 0.0));
	TubeLight->SetIntensityUnits(ELightUnits::Lumens);
	TubeLight->SetUseTemperature(true);
	TubeLight->SetBarnDoorLength(0.f);

	BulbLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("BulbLight"));
	BulbLight->SetupAttachment(SwingPivot);
	BulbLight->SetIntensityUnits(ELightUnits::Lumens);
	BulbLight->SetUseTemperature(true);
	BulbLight->SetSourceRadius(2.5f);
}

void ABSFluorescentLight::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(MeshComponent, Mesh);
	ConfigureLights();
}

void ABSFluorescentLight::ConfigureLights()
{
	const UStaticMesh* Housing = MeshComponent->GetStaticMesh();
	const FBox Box = Housing ? Housing->GetBoundingBox() : FBox(FVector(-60.0, -8.0, -10.0), FVector(60.0, 8.0, 0.0));
	const FVector Center = Box.GetCenter();
	const FVector Size = Box.GetSize();

	TubeLight->SetRelativeLocation(FVector(Center.X, Center.Y, Box.Min.Z - 1.0) + LightOffset);
	// Pointing down, the source height lies along X and its width along Y.
	TubeLight->SetSourceHeight(FMath::Max(static_cast<float>(Size.X) * 0.94f, 4.f));
	TubeLight->SetSourceWidth(FMath::Max(static_cast<float>(Size.Y) * 0.8f, 4.f));
	TubeLight->SetTemperature(Temperature);
	BulbLight->SetRelativeLocation(FVector(Center.X, Center.Y, FMath::Lerp(Box.Min.Z, Box.Max.Z, 0.35)) + LightOffset);
	BulbLight->SetTemperature(BulbTemperature);

	ULocalLightComponent* const Lights[] = { TubeLight.Get(), BulbLight.Get() };
	for (ULocalLightComponent* Light : Lights)
	{
		const bool bUsed = (Light == Lights[1]) == bCaged;
		Light->SetVisibility(bUsed);
		Light->SetIntensity(bUsed ? Lumens : 0.f);
		Light->SetAttenuationRadius(AttenuationRadius);
		Light->SetVolumetricScatteringIntensity(VolumetricScattering);
		Light->SetCastShadows(bCastShadows);
	}
}

void ABSFluorescentLight::BeginPlay()
{
	Super::BeginPlay();
	BSWorld::CollectScalarMaterials(MeshComponent, TEXT("EmissiveStrength"), Emissives, EmissiveBase);
	Model.Configure(static_cast<BSLogic::EFlickerMode>(FlickerMode), FCrc::StrCrc32(*GetName()), BSWorld::ReduceFlashes(this));
	LastAdvance = GetWorld()->GetTimeSeconds();

	UBSPowerSubsystem* Power = BSWorld::WorldSubsystem<UBSPowerSubsystem>(this);
	if (Power) { Power->OnCircuitLiveChanged.AddDynamic(this, &ABSFluorescentLight::HandleCircuitChanged); }
	if (!Power || Circuit.IsNone() || Power->IsCircuitLive(Circuit)) { SwitchOn(); }
	else { ApplyBrightness(); }

	bSwingActive = bSwinging;
	Wake();
}

void ABSFluorescentLight::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UAudioComponent* Sound = Buzz.Get()) { Sound->Stop(); }
	Super::EndPlay(EndPlayReason);
}

void ABSFluorescentLight::HandleCircuitChanged(FName ChangedCircuit, bool bLive)
{
	if (ChangedCircuit != Circuit || Circuit.IsNone()) { return; }
	FTimerManager& Timers = GetWorldTimerManager();
	Timers.ClearTimer(PowerTimer);
	if (bLive)
	{
		// Starters never fire in step.
		Timers.SetTimer(PowerTimer, this, &ABSFluorescentLight::SwitchOn, FMath::FRandRange(0.02f, 0.6f), false);
		return;
	}
	const UBSPowerSubsystem* Power = BSWorld::WorldSubsystem<UBSPowerSubsystem>(this);
	const float Delay = Power ? Power->GetShutdownDelay(Circuit, GetActorLocation()) : 0.f;
	if (Delay > 0.01f) { Timers.SetTimer(PowerTimer, this, &ABSFluorescentLight::SwitchOff, Delay, false); }
	else { SwitchOff(); }
}

void ABSFluorescentLight::SwitchOn()
{
	// No starter show while the level fades in or a save is being restored.
	const bool bInstant = GetWorld()->GetTimeSeconds() < 1.5;
	AdvanceBrightness();
	Model.SetReduceFlashes(BSWorld::ReduceFlashes(this));
	Model.PowerOn(bInstant || bCaged);
	Wake();
}

void ABSFluorescentLight::SwitchOff()
{
	if (!Model.IsPowered()) { return; }
	AdvanceBrightness();
	Model.PowerOff();
	if (GetWorld()->GetTimeSeconds() > 1.5) { BSWorld::PlayImpact(this, EBSSurface::Metal, GetActorLocation(), 0.18f); }
	Wake();
}

void ABSFluorescentLight::SetFlickerMode(EBSFlickerMode NewMode)
{
	if (FlickerMode == NewMode) { return; }
	FlickerMode = NewMode;
	const bool bWasPowered = Model.IsPowered();
	Model.Configure(static_cast<BSLogic::EFlickerMode>(FlickerMode), FCrc::StrCrc32(*GetName()), BSWorld::ReduceFlashes(this));
	if (bWasPowered) { Model.PowerOn(true); }
	Wake();
}

void ABSFluorescentLight::SetActorHiddenInGame(bool bNewHidden)
{
	Super::SetActorHiddenInGame(bNewHidden);
	if (HasActorBegunPlay()) { UpdateBuzz(); }
}

void ABSFluorescentLight::Wake()
{
	GetWorldTimerManager().ClearTimer(WakeTimer);
	SetActorTickEnabled(true);
}

void ABSFluorescentLight::AdvanceBrightness()
{
	const double Now = GetWorld()->GetTimeSeconds();
	Model.Advance(static_cast<float>(Now - LastAdvance));
	LastAdvance = Now;
}

void ABSFluorescentLight::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	AdvanceBrightness();
	const int32 Strikes = Model.ConsumeStrikes();
	if (Strikes > 0 && !bCaged) { BSWorld::PlayCueAttached(this, TEXT("Fluoro_Start"), SwingPivot); }
	ApplyBrightness();
	const bool bMoving = bSwingActive && UpdateSwing(DeltaSeconds);

	const float Constant = Model.SecondsUntilChange();
	if (bMoving || Constant < 0.05f) { return; }
	SetActorTickEnabled(false);
	if (Constant < BSLogic::FFlickerModel::Forever * 0.5f)
	{
		Model.SetReduceFlashes(BSWorld::ReduceFlashes(this));
		GetWorldTimerManager().SetTimer(WakeTimer, this, &ABSFluorescentLight::Wake, Constant, false);
	}
}

void ABSFluorescentLight::ApplyBrightness()
{
	const float Level = Model.GetLevel();
	if (FMath::IsNearlyEqual(Level, AppliedLevel, 0.001f)) { return; }
	AppliedLevel = Level;
	ULocalLightComponent* Light = bCaged ? static_cast<ULocalLightComponent*>(BulbLight.Get()) : TubeLight.Get();
	Light->SetIntensity(Lumens * Level);
	// An unlit shadow caster still costs shadow maps.
	Light->SetVisibility(Level > 0.004f);
	for (int32 Index = 0; Index < Emissives.Num(); ++Index)
	{
		Emissives[Index]->SetScalarParameterValue(TEXT("EmissiveStrength"), EmissiveBase[Index] * Level);
	}
	UpdateBuzz();
}

void ABSFluorescentLight::UpdateBuzz()
{
	const bool bWanted = bBuzz && !bCaged && !IsHidden() && AppliedLevel > 0.02f;
	if (bWanted && !Buzz.IsValid())
	{
		Buzz = BSWorld::PlayCueAttached(this, TEXT("Fluoro_Buzz"), SwingPivot);
		if (Buzz.IsValid()) { BuzzBaseVolume = Buzz->VolumeMultiplier; }
	}
	else if (!bWanted && Buzz.IsValid() && (!Model.IsPowered() || IsHidden()))
	{
		Buzz->FadeOut(0.05f, 0.f);
		Buzz = nullptr;
	}
	if (UAudioComponent* Sound = Buzz.Get())
	{
		// A struggling tube hums louder than a healthy one.
		const float Strain = FlickerMode == EBSFlickerMode::Steady ? 0.55f : 1.f;
		Sound->SetVolumeMultiplier(BuzzBaseVolume * Strain * FMath::Lerp(0.25f, 1.f, AppliedLevel));
	}
}

void ABSFluorescentLight::Nudge(FVector Push)
{
	const FVector Local = GetActorTransform().InverseTransformVectorNoScale(Push);
	const double Omega = FMath::Sqrt(981.0 / FMath::Max(SwingLength, 10.f));
	SwingSpeed += FVector2D(Local.X, Local.Y) * Omega;
	bSwingActive = true;
	Wake();
}

bool ABSFluorescentLight::UpdateSwing(float DeltaSeconds)
{
	const double Dt = FMath::Min(DeltaSeconds, 0.05f);
	const double OmegaSquared = 981.0 / FMath::Max(SwingLength, 10.f);
	if (bSwinging && SwingAngle.SizeSquared() + SwingSpeed.SizeSquared() / OmegaSquared < FMath::Square(SwingDegrees * 0.55))
	{
		// A draught adds a little energy whenever the swing dies down.
		const FVector2D Direction = SwingSpeed.IsNearlyZero(0.01) ? FVector2D(1.0, 0.35).GetSafeNormal() : SwingSpeed.GetSafeNormal();
		SwingSpeed += Direction * (SwingDegrees * FMath::Sqrt(OmegaSquared) * 0.6 * Dt);
	}
	SwingSpeed -= SwingAngle * (OmegaSquared * Dt);
	SwingSpeed *= FMath::Exp(-0.22 * Dt);
	SwingAngle += SwingSpeed * Dt;
	if (MeshComponent->WasRecentlyRendered(0.25f) || BSWorld::IsPlayerFacing(this, GetActorLocation(), 2000.f, -1.f))
	{
		// Positive pitch carries the hanging end towards +X, positive roll towards -Y.
		SwingPivot->SetRelativeRotation(FRotator(SwingAngle.X, 0.0, -SwingAngle.Y));
	}
	if (!bSwinging && SwingAngle.SizeSquared() < 0.0025 && SwingSpeed.SizeSquared() < 0.02)
	{
		SwingPivot->SetRelativeRotation(FRotator::ZeroRotator);
		SwingAngle = FVector2D::ZeroVector;
		SwingSpeed = FVector2D::ZeroVector;
		bSwingActive = false;
	}
	return bSwingActive;
}

void ABSFluorescentLight::CaptureState_Implementation(FBSActorState& OutState) const
{
	BSState::SetInt(OutState, TEXT("Mode"), static_cast<int32>(FlickerMode));
}

void ABSFluorescentLight::RestoreState_Implementation(const FBSActorState& State)
{
	SetFlickerMode(static_cast<EBSFlickerMode>(FMath::Clamp(BSState::GetInt(State, TEXT("Mode"), static_cast<int32>(FlickerMode)), 0, 3)));
}

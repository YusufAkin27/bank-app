#include "Environment/BSWeatherController.h"

#include "CollisionQueryParams.h"
#include "Components/DirectionalLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Environment/BSExposureSubsystem.h"
#include "Environment/BSRippleSubsystem.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Interaction/BSWorldHelpers.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "TimerManager.h"

namespace BSWeatherTuning
{
	constexpr float SlowInterval = 0.05f;
	constexpr float NearThunderMeters = 1000.f;
	constexpr double RoofCheckHeight = 4000.0;
}

ABSWeatherController::ABSWeatherController()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = BSWeatherTuning::SlowInterval;

	SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(SceneRoot);

	LightningLight = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("LightningLight"));
	LightningLight->SetupAttachment(SceneRoot);
	LightningLight->SetIntensity(0.f);
	LightningLight->SetVisibility(false);
	LightningLight->SetLightColor(FLinearColor(0.72f, 0.82f, 1.f));
	LightningLight->SetAtmosphereSunLight(false);
	LightningLight->DynamicShadowDistanceMovableLight = 6000.f;
	// Leaves the forward and volumetric fog slot to the moon.
	LightningLight->ForwardShadingPriority = -1;

	MoonLight = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("MoonLight"));
	MoonLight->SetupAttachment(SceneRoot);
	MoonLight->SetVisibility(false);
	MoonLight->SetAtmosphereSunLight(false);
	MoonLight->SetUseTemperature(true);
	// Angular size of the moon plus haze: crisp near the window bars, soft further away.
	MoonLight->LightSourceAngle = 0.7f;

	RainEffect = CreateDefaultSubobject<UNiagaraComponent>(TEXT("RainEffect"));
	RainEffect->SetupAttachment(SceneRoot);
	RainEffect->SetAutoActivate(false);
	RainEffect->SetUsingAbsoluteLocation(true);
	RainEffect->SetUsingAbsoluteRotation(true);
}

void ABSWeatherController::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	MoonLight->SetIntensity(MoonLux);
	MoonLight->SetTemperature(MoonTemperature);
	MoonLight->SetWorldRotation(MoonRotation);
}

void ABSWeatherController::BeginPlay()
{
	Super::BeginPlay();
	const ABSWeatherController* Defaults = GetDefault<ABSWeatherController>();
	const float Scale = UBSExposureSubsystem::DarkScale(this);
	BoltLux = UBSExposureSubsystem::IfDefault(LightningLux, Defaults->LightningLux, Scale);
	MoonLight->SetIntensity(UBSExposureSubsystem::IfDefault(MoonLux, Defaults->MoonLux, Scale));
	for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
	{
		Moon = Cast<UDirectionalLightComponent>(It->GetLightComponent());
		break;
	}
	if (!Moon.IsValid() && bProvideMoon)
	{
		MoonLight->SetVisibility(true);
		Moon = MoonLight;
	}
	// A static or stationary map light keeps its baked intensity.
	if (Moon.IsValid() && Moon->Mobility != EComponentMobility::Movable) { Moon = nullptr; }
	if (Moon.IsValid()) { MoonBase = Moon->Intensity; }

	CurrentRain = RainIntensity;
	Wetness = RainIntensity > 0.05f ? 1.f : 0.f;
	if (UNiagaraSystem* System = RainSystem.IsNull() ? nullptr : RainSystem.LoadSynchronous()) { RainEffect->SetAsset(System); }
	NoiseTime = FMath::FRandRange(0.f, 500.f);
	ScheduleLightning();
}

void ABSWeatherController::SetRainIntensity(float NewIntensity)
{
	RainIntensity = FMath::Clamp(NewIntensity, 0.f, 1.f);
}

void ABSWeatherController::SetWindStrength(float NewStrength)
{
	WindStrength = FMath::Clamp(NewStrength, 0.f, 1.f);
}

void ABSWeatherController::SetMoonShare(float NewShare, float BlendSeconds)
{
	MoonBlend.SetTarget(NewShare, BlendSeconds);
}

void ABSWeatherController::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	NoiseTime += DeltaSeconds;
	CurrentRain = FMath::FInterpConstantTo(CurrentRain, FMath::Clamp(RainIntensity, 0.f, 1.f), DeltaSeconds, 1.f / FMath::Max(RainBlendSeconds, 0.1f));
	// Surfaces get wet within a minute and need far longer to dry.
	Wetness = FMath::FInterpConstantTo(Wetness, CurrentRain > 0.05f ? 1.f : 0.f, DeltaSeconds, CurrentRain > 0.05f ? 1.f / 40.f : 1.f / 400.f);

	// Slow swell plus short gusts, 0..1.
	const float Swell = FMath::PerlinNoise1D(NoiseTime * 0.11f) * 0.5f + 0.5f;
	const float Squall = FMath::Max(0.f, FMath::PerlinNoise1D(NoiseTime * 0.63f + 71.f));
	const float Gust = FMath::Clamp(Swell * 0.7f + Squall * 0.6f, 0.f, 1.f);
	PublishWeather(Gust);

	if (Moon.IsValid())
	{
		const float Cloud = FMath::PerlinNoise1D(NoiseTime * 0.045f + 13.f) * 0.5f + 0.5f;
		Moon->SetIntensity(MoonBase * MoonBlend.Advance(DeltaSeconds) * (1.f - CloudDimming * Cloud));
	}
	UpdateRainEffect();
	if (Flash.IsActive()) { UpdateFlash(DeltaSeconds); }
}

void ABSWeatherController::PublishWeather(float Gust) const
{
	UBSRippleSubsystem* Shared = BSWorld::WorldSubsystem<UBSRippleSubsystem>(this);
	if (!Shared) { return; }
	const FVector Direction = FRotator(0.0, WindYaw, 0.0).Vector();
	Shared->SetScalar(TEXT("RainIntensity"), CurrentRain);
	Shared->SetScalar(TEXT("WindStrength"), WindStrength);
	Shared->SetScalar(TEXT("WindGust"), Gust * WindStrength);
	Shared->SetScalar(TEXT("Wetness"), Wetness);
	Shared->SetVector(TEXT("WindDirection"), FLinearColor(Direction));
}

void ABSWeatherController::UpdateRainEffect()
{
	if (!RainEffect->GetAsset()) { return; }
	const bool bRaining = CurrentRain > 0.02f;
	if (bRaining != RainEffect->IsActive())
	{
		if (bRaining) { RainEffect->Activate(); } else { RainEffect->Deactivate(); }
	}
	FVector ViewLocation;
	FRotator ViewRotation;
	if (!bRaining || !BSWorld::GetPlayerView(this, ViewLocation, ViewRotation)) { return; }

	RainEffect->SetWorldLocation(ViewLocation);
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(BSRoof), false, GetWorld()->GetFirstPlayerController() ? GetWorld()->GetFirstPlayerController()->GetPawn() : nullptr);
	const bool bCovered = GetWorld()->LineTraceTestByChannel(ViewLocation, ViewLocation + FVector(0.0, 0.0, BSWeatherTuning::RoofCheckHeight), ECC_Visibility, Params);
	const FVector Wind = FRotator(0.0, WindYaw, 0.0).Vector() * (WindStrength * 900.0);
	RainEffect->SetVariableFloat(TEXT("RainIntensity"), CurrentRain);
	RainEffect->SetVariableFloat(TEXT("WindX"), static_cast<float>(Wind.X));
	RainEffect->SetVariableFloat(TEXT("WindY"), static_cast<float>(Wind.Y));
	RainEffect->SetVariableFloat(TEXT("Covered"), bCovered ? 1.f : 0.f);
}

void ABSWeatherController::ScheduleLightning()
{
	if (MaxLightning <= 0.f) { return; }
	const float Shortest = FMath::Max(MinLightning, 2.f);
	GetWorldTimerManager().SetTimer(LightningTimer, this, &ABSWeatherController::RandomLightning, FMath::FRandRange(Shortest, FMath::Max(Shortest, MaxLightning)), false);
}

void ABSWeatherController::RandomLightning()
{
	ScheduleLightning();
	// Squared: most bolts are far away.
	TriggerLightning(FMath::Lerp(NearestBolt, FarthestBolt, 1.f - FMath::Square(FMath::FRand())));
}

void ABSWeatherController::TriggerLightning(float DistanceMeters)
{
	const float Strength = BSLogic::FLightningFlash::Falloff(DistanceMeters);
	Flash.Begin(static_cast<uint32>(FMath::Rand()) + 1u, Strength, BSWorld::ReduceFlashes(this));
	// Each bolt stands somewhere else in the sky, so window shadows jump to a new place.
	const FRotator Direction(FMath::FRandRange(-48.f, -22.f), FMath::FRandRange(-180.f, 180.f), 0.f);
	LightningLight->SetWorldRotation(Direction);
	if (UBSRippleSubsystem* Shared = BSWorld::WorldSubsystem<UBSRippleSubsystem>(this))
	{
		Shared->SetVector(TEXT("LightningDirection"), FLinearColor(-Direction.Vector()));
	}
	SetActorTickInterval(0.f);

	const float Delay = BSLogic::FLightningFlash::ThunderDelay(DistanceMeters);
	FTimerHandle ThunderTimer;
	GetWorldTimerManager().SetTimer(ThunderTimer, FTimerDelegate::CreateUObject(this, &ABSWeatherController::PlayThunder, DistanceMeters), FMath::Max(Delay, 0.02f), false);
	OnLightning.Broadcast(DistanceMeters);
}

void ABSWeatherController::UpdateFlash(float DeltaSeconds)
{
	const float Level = Flash.Advance(DeltaSeconds);
	const bool bActive = Flash.IsActive();
	// Off between the strokes: a light registered at zero intensity gets no render proxy.
	LightningLight->SetVisibility(bActive && Level > 0.001f);
	LightningLight->SetIntensity(BoltLux * Level);
	if (UBSRippleSubsystem* Shared = BSWorld::WorldSubsystem<UBSRippleSubsystem>(this))
	{
		Shared->SetScalar(TEXT("LightningFlash"), bActive ? Level : 0.f);
	}
	if (!bActive) { SetActorTickInterval(BSWeatherTuning::SlowInterval); }
}

void ABSWeatherController::PlayThunder(float DistanceMeters) const
{
	FVector ViewLocation;
	FRotator ViewRotation;
	if (!BSWorld::GetPlayerView(this, ViewLocation, ViewRotation)) { return; }
	const FVector Direction = -LightningLight->GetForwardVector();
	const float Loudness = FMath::Clamp(0.3f + 0.9f * BSLogic::FLightningFlash::Falloff(DistanceMeters), 0.3f, 1.f);
	BSWorld::PlayCueAt(this, DistanceMeters < BSWeatherTuning::NearThunderMeters ? TEXT("Thunder_Near") : TEXT("Thunder_Far"), ViewLocation + Direction * 400.0, Loudness);
}

void ABSWeatherController::CaptureState_Implementation(FBSActorState& OutState) const
{
	BSState::SetFloat(OutState, TEXT("Rain"), RainIntensity);
	BSState::SetFloat(OutState, TEXT("Wind"), WindStrength);
	BSState::SetFloat(OutState, TEXT("Moon"), MoonBlend.GetTarget());
}

void ABSWeatherController::RestoreState_Implementation(const FBSActorState& State)
{
	SetRainIntensity(BSState::GetFloat(State, TEXT("Rain"), RainIntensity));
	SetWindStrength(BSState::GetFloat(State, TEXT("Wind"), WindStrength));
	CurrentRain = RainIntensity;
	SetMoonShare(BSState::GetFloat(State, TEXT("Moon"), MoonBlend.GetTarget()), 0.f);
}

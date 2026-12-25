#include "Player/BSLightSensorComponent.h"

#include "CollisionQueryParams.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/LocalLightComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/World.h"
#include "Environment/BSExposureSubsystem.h"
#include "GameFramework/Actor.h"
#include "TimerManager.h"
#include "UObject/UObjectIterator.h"

namespace BSLightSensor
{
	constexpr float Interval = 0.25f;
	constexpr double RefreshSeconds = 4.0;
	constexpr float IgnoreBelowLux = 0.03f;
	constexpr double SkyTraceCm = 6000.0;
}

UBSLightSensorComponent::UBSLightSensorComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UBSLightSensorComponent::BeginPlay()
{
	Super::BeginPlay();
	LuxScale = UBSExposureSubsystem::DarkScale(this);
	GetWorld()->GetTimerManager().SetTimer(SampleTimer, this, &UBSLightSensorComponent::Sample, BSLightSensor::Interval, true);
}

void UBSLightSensorComponent::RefreshLights()
{
	Lights.Reset();
	const UWorld* World = GetWorld();
	for (TObjectIterator<ULightComponent> It; It; ++It)
	{
		if (It->GetWorld() == World && It->GetOwner() != GetOwner() && It->IsRegistered()) { Lights.Add(*It); }
	}
}

bool UBSLightSensorComponent::IsBlocked(const FVector& Point, const FVector& LightPosition) const
{
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(BSLightSensor), false, GetOwner());
	FHitResult Hit;
	if (!GetWorld()->LineTraceSingleByChannel(Hit, Point, LightPosition, ECC_Visibility, Params)) { return false; }
	// Lamps sit inside or against their own fixture.
	return FVector::DistSquared(Hit.ImpactPoint, LightPosition) > FMath::Square(35.0);
}

float UBSLightSensorComponent::IlluminanceFrom(const ULightComponent& Light, const FVector& Point) const
{
	if (!Light.IsVisible() || !Light.bAffectsWorld || Light.Intensity <= 0.f) { return 0.f; }

	if (const UDirectionalLightComponent* Moon = Cast<UDirectionalLightComponent>(&Light))
	{
		if (Moon->Intensity < BSLightSensor::IgnoreBelowLux * LuxScale) { return 0.f; }
		return IsBlocked(Point, Point - Moon->GetForwardVector() * BSLightSensor::SkyTraceCm) ? 0.f : Moon->Intensity;
	}

	const ULocalLightComponent* Local = Cast<ULocalLightComponent>(&Light);
	if (!Local) { return 0.f; }
	const FVector Position = Local->GetComponentLocation();
	const FVector ToPoint = Point - Position;
	const double DistanceSquared = ToPoint.SizeSquared();
	if (DistanceSquared > FMath::Square(static_cast<double>(Local->AttenuationRadius))) { return 0.f; }

	const FVector Direction = ToPoint.GetSafeNormal();
	const double Facing = FVector::DotProduct(Direction, Local->GetForwardVector());
	float CosHalfCone = -1.f;
	float Shape = 1.f;
	if (const USpotLightComponent* Spot = Cast<USpotLightComponent>(Local))
	{
		CosHalfCone = Spot->GetCosHalfConeAngle();
		if (Facing < CosHalfCone) { return 0.f; }
	}
	else if (Local->IsA<URectLightComponent>())
	{
		CosHalfCone = 0.f;
		Shape = static_cast<float>(FMath::Max(0.0, Facing));
	}

	const float Candela = Local->Intensity * ULocalLightComponent::GetUnitsConversionFactor(Local->IntensityUnits, ELightUnits::Candelas, CosHalfCone);
	const double Metres2 = FMath::Max(DistanceSquared * 1e-4, 0.04);
	const float Result = static_cast<float>(Candela * Shape / Metres2);
	return Result < BSLightSensor::IgnoreBelowLux * LuxScale || IsBlocked(Point, Position) ? 0.f : Result;
}

void UBSLightSensorComponent::Sample()
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now >= NextRefresh)
	{
		NextRefresh = Now + BSLightSensor::RefreshSeconds;
		RefreshLights();
	}

	const FVector Point = GetOwner()->GetActorLocation() + FVector(0.0, 0.0, 25.0);
	float Total = 0.f;
	for (const TWeakObjectPtr<ULightComponent>& Light : Lights)
	{
		if (const ULightComponent* Component = Light.Get()) { Total += IlluminanceFrom(*Component, Point); }
		// Bright enough to be certain; save the remaining traces.
		if (Total > LitAboveLux * LuxScale * 4.f) { break; }
	}
	Lux = Total;

	const bool bOwnLight = OwnLight > 0.2f;
	bDark = !bOwnLight && Lux < (bDark ? LitAboveLux : DarkBelowLux) * LuxScale;
	DarkSeconds = bDark ? DarkSeconds + BSLightSensor::Interval : 0.f;
}

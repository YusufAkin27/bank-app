#include "Environment/BSMenuCamera.h"

#include "Camera/CameraComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

ABSMenuCamera::ABSMenuCamera()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCameraComponent()->SetConstraintAspectRatio(false);
	GetCameraComponent()->SetMobility(EComponentMobility::Movable);
}

void ABSMenuCamera::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	GetCameraComponent()->SetFieldOfView(FieldOfView);
}

void ABSMenuCamera::BeginPlay()
{
	Super::BeginPlay();
	Origin = GetActorTransform();
	// The controller may appear after the level's actors.
	GetWorldTimerManager().SetTimer(ViewTimer, this, &ABSMenuCamera::TakeView, 0.05f, true, 0.f);
}

void ABSMenuCamera::TakeView()
{
	APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	if (!Controller) { return; }
	GetWorldTimerManager().ClearTimer(ViewTimer);
	Controller->SetViewTarget(this);
}

void ABSMenuCamera::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Elapsed += DeltaSeconds;
	const bool bPath = !A.IsZero() || !B.IsZero();
	// Cosine ping-pong: no visible stop at the ends.
	const double Alpha = bPath ? 0.5 - 0.5 * FMath::Cos(Elapsed / FMath::Max(Seconds, 1.f) * UE_DOUBLE_PI) : 0.0;
	const FVector Location = bPath ? FMath::Lerp(A, B, Alpha) : Origin.GetLocation();
	const FRotator Drift(FMath::PerlinNoise1D(Elapsed * 0.13f) * DriftDegrees, FMath::PerlinNoise1D(Elapsed * 0.11f + 37.f) * DriftDegrees, 0.0);
	SetActorLocationAndRotation(Location, Origin.Rotator() + TurnAtB * Alpha + Drift);
}

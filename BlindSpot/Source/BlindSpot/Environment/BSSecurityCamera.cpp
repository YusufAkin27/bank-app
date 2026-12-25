#include "Environment/BSSecurityCamera.h"

#include "Components/SceneCaptureComponent2D.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Interaction/BSWorldHelpers.h"
#include "TimerManager.h"

ABSSecurityCamera::ABSSecurityCamera()
{
	SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(SceneRoot);
	Head = CreateDefaultSubobject<USceneComponent>(TEXT("Head"));
	Head->SetupAttachment(SceneRoot);
	MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	MeshComponent->SetupAttachment(Head);
	MeshComponent->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	MeshComponent->SetCanEverAffectNavigation(false);
	// Never in front of its own lens.
	MeshComponent->SetHiddenInSceneCapture(true);

	Capture = CreateDefaultSubobject<USceneCaptureComponent2D>(TEXT("Capture"));
	Capture->SetupAttachment(Head);
	Capture->bCaptureEveryFrame = false;
	Capture->bCaptureOnMovement = false;
	Capture->bAlwaysPersistRenderingState = true;
	Capture->CaptureSource = ESceneCaptureSource::SCS_FinalColorLDR;
	Capture->MaxViewDistanceOverride = 6000.f;
	Capture->ShowFlags.SetMotionBlur(false);
	Capture->ShowFlags.SetTemporalAA(false);
	Capture->ShowFlags.SetLumenGlobalIllumination(false);
	Capture->ShowFlags.SetLumenReflections(false);
	Capture->ShowFlags.SetScreenSpaceReflections(false);

	FPostProcessSettings& Look = Capture->PostProcessSettings;
	Look.bOverride_ColorSaturation = true;
	Look.ColorSaturation = FVector4(0.0, 0.0, 0.0, 1.0);
	Look.bOverride_ColorContrast = true;
	Look.ColorContrast = FVector4(1.2, 1.2, 1.2, 1.0);
	Look.bOverride_VignetteIntensity = true;
	Look.VignetteIntensity = 0.7f;
	Look.bOverride_AutoExposureBias = true;
}

void ABSSecurityCamera::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(MeshComponent, Mesh);
	Capture->SetRelativeLocation(LensOffset);
	Capture->FOVAngle = FieldOfView;
	Capture->PostProcessSettings.AutoExposureBias = ExposureBias;
}

void ABSSecurityCamera::BeginPlay()
{
	Super::BeginPlay();
	Capture->HiddenActors.AddUnique(this);
}

FName ABSSecurityCamera::GetSaveId_Implementation() const
{
	// Nothing about a camera changes.
	return NAME_None;
}

ABSSecurityCamera* ABSSecurityCamera::Find(const UObject* Context, FName Id)
{
	UWorld* World = Context ? Context->GetWorld() : nullptr;
	if (!World || Id.IsNone()) { return nullptr; }
	for (TActorIterator<ABSSecurityCamera> It(World); It; ++It) { if (It->CameraId == Id) { return *It; } }
	return nullptr;
}

UTextureRenderTarget2D* ABSSecurityCamera::GetFeed()
{
	if (!Feed)
	{
		Feed = NewObject<UTextureRenderTarget2D>(this, NAME_None, RF_Transient);
		Feed->RenderTargetFormat = RTF_RGBA8_SRGB;
		Feed->ClearColor = FLinearColor::Black;
		Feed->InitAutoFormat(FMath::Clamp(Resolution.X, 64, 1280), FMath::Clamp(Resolution.Y, 64, 1024));
		Feed->UpdateResourceImmediate(true);
		Capture->TextureTarget = Feed;
	}
	return Feed;
}

void ABSSecurityCamera::AddWatcher(const UObject* Watcher)
{
	Watchers.AddUnique(Watcher);
	GetFeed();
	if (!GetWorldTimerManager().IsTimerActive(FrameTimer))
	{
		GetWorldTimerManager().SetTimer(FrameTimer, this, &ABSSecurityCamera::CaptureFrame, 1.f / FMath::Clamp(FramesPerSecond, 1.f, 30.f), true, 0.f);
	}
}

void ABSSecurityCamera::RemoveWatcher(const UObject* Watcher)
{
	Watchers.RemoveAll([Watcher](const TWeakObjectPtr<const UObject>& Entry) { return !Entry.IsValid() || Entry.Get() == Watcher; });
	if (Watchers.IsEmpty()) { GetWorldTimerManager().ClearTimer(FrameTimer); }
}

void ABSSecurityCamera::CaptureFrame()
{
	if (PanDegrees > 0.f)
	{
		const double Phase = GetWorld()->GetTimeSeconds() * UE_DOUBLE_TWO_PI / FMath::Max(PanSeconds, 1.f);
		Head->SetRelativeRotation(FRotator(0.0, FMath::Sin(Phase) * PanDegrees, 0.0));
	}
	Capture->CaptureSceneDeferred();
}

#include "UI/BSInspectStage.h"

#include "Components/SceneCaptureComponent2D.h"
#include "Components/SceneComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Rendering/DrawElements.h"
#include "Widgets/SLeafWidget.h"

namespace
{
	const FVector StageLocation(0.0, 0.0, -80000.0);
	constexpr float CameraFov = 28.f;
}

ABSInspectStage::ABSInspectStage()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Pivot = CreateDefaultSubobject<USceneComponent>(TEXT("Pivot"));
	Pivot->SetupAttachment(RootComponent);
	Item = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Item"));
	Item->SetupAttachment(Pivot);
	Item->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Item->bForceMipStreaming = true;

	const auto MakeLight = [this](FName Name, const FVector& At, float Candelas, float Kelvin)
	{
		USpotLightComponent* Light = CreateDefaultSubobject<USpotLightComponent>(Name);
		Light->SetupAttachment(RootComponent);
		Light->SetRelativeLocation(At);
		Light->SetRelativeRotation((-At).Rotation());
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetIntensity(Candelas);
		Light->SetUseTemperature(true);
		Light->SetTemperature(Kelvin);
		Light->SetAttenuationRadius(500.f);
		Light->SetInnerConeAngle(18.f);
		Light->SetOuterConeAngle(40.f);
		return Light;
	};
	Key = MakeLight(TEXT("Key"), FVector(-70.0, -60.0, 70.0), 3.2f, 2700.f);
	Rim = MakeLight(TEXT("Rim"), FVector(60.0, 70.0, 50.0), 1.8f, 8500.f);

	Camera = CreateDefaultSubobject<USceneCaptureComponent2D>(TEXT("Camera"));
	Camera->SetupAttachment(RootComponent);
	Camera->FOVAngle = CameraFov;
	Camera->bCaptureEveryFrame = false;
	Camera->bCaptureOnMovement = false;
	Camera->bAlwaysPersistRenderingState = true;
	Camera->CaptureSource = ESceneCaptureSource::SCS_FinalColorLDR; // VERIFY-UE58: tone and gamma with RTF_RGBA8
	Camera->PrimitiveRenderMode = ESceneCapturePrimitiveRenderMode::PRM_UseShowOnlyList;
	Camera->ShowFlags.SetFog(false);
	Camera->ShowFlags.SetVolumetricFog(false);
	Camera->ShowFlags.SetAtmosphere(false);
	Camera->ShowFlags.SetSkyLighting(false);
	Camera->ShowFlags.SetDirectionalLights(false);
	Camera->ShowFlags.SetMotionBlur(false);
	Camera->ShowFlags.SetLumenGlobalIllumination(false);
	Camera->ShowFlags.SetLumenReflections(false);
	Camera->PostProcessSettings.bOverride_AutoExposureMethod = true;
	Camera->PostProcessSettings.AutoExposureMethod = EAutoExposureMethod::AEM_Manual;
	Camera->PostProcessSettings.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
	Camera->PostProcessSettings.AutoExposureApplyPhysicalCameraExposure = false;
	Camera->PostProcessSettings.bOverride_AutoExposureBias = true;
	Camera->PostProcessSettings.AutoExposureBias = 0.f;
	Camera->PostProcessSettings.bOverride_VignetteIntensity = true;
	Camera->PostProcessSettings.VignetteIntensity = 0.f;
}

ABSInspectStage* ABSInspectStage::Spawn(UWorld* World, FIntPoint Resolution)
{
	if (!World) { return nullptr; }
	// The bag's stage stays alive below an inspection opened from it; side by side their lights do not mix.
	FVector At = StageLocation;
	for (TActorIterator<ABSInspectStage> It(World); It; ++It) { At.Y += 3000.0; }
	FActorSpawnParameters Params;
	Params.ObjectFlags |= RF_Transient;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ABSInspectStage* Stage = World->SpawnActor<ABSInspectStage>(At, FRotator::ZeroRotator, Params);
	if (Stage)
	{
		Stage->Target = NewObject<UTextureRenderTarget2D>(Stage);
		Stage->Target->RenderTargetFormat = RTF_RGBA8;
		Stage->Target->ClearColor = FLinearColor::Black;
		Stage->Target->InitAutoFormat(static_cast<uint32>(Resolution.X), static_cast<uint32>(Resolution.Y));
		Stage->Camera->TextureTarget = Stage->Target;
		Stage->Camera->ShowOnlyComponent(Stage->Item);
	}
	return Stage;
}

void ABSInspectStage::SetItem(const TSoftObjectPtr<UStaticMesh>& Mesh)
{
	UStaticMesh* Loaded = Mesh.LoadSynchronous();
	Item->SetStaticMesh(Loaded);
	WantedZoom = ZoomFactor = 1.f;
	if (!Loaded) { return; }

	const FBoxSphereBounds Bounds = Loaded->GetBounds();
	Item->SetRelativeLocation(-Bounds.Origin);
	BaseDistance = static_cast<float>(Bounds.SphereRadius) / FMath::Tan(FMath::DegreesToRadians(CameraFov * 0.5f)) * 1.35f;

	// Flat things (photos, cards, papers) lie on their thin axis: turn that face to the camera.
	const FVector E = Bounds.BoxExtent;
	const int32 Thin = E.X <= E.Y && E.X <= E.Z ? 0 : E.Y <= E.Z ? 1 : 2;
	const double Middle = E.X + E.Y + E.Z - E.GetMin() - E.GetMax();
	FrontAxis = FVector::ZeroVector;
	FrontAxis[Thin] = 1.0;
	if (E.GetMin() < Middle * 0.35)
	{
		// The camera looks along +X, so the readable face points to -X; the longer side stays upright or level as built.
		const FVector UpAxis = Thin == 2 ? FVector::ForwardVector : FVector::UpVector;
		Wanted = FRotationMatrix::MakeFromXZ(FrontAxis, UpAxis).ToQuat().Inverse();
		Wanted = FQuat(FVector::UpVector, UE_DOUBLE_PI) * Wanted;
	}
	else { Wanted = FRotator(-14.0, 28.0, 0.0).Quaternion(); }
	Pivot->SetRelativeRotation(Wanted);
}

void ABSInspectStage::Turn(float Yaw, float Pitch)
{
	Wanted = FQuat(FVector::UpVector, FMath::DegreesToRadians(-Yaw)) * FQuat(FVector::RightVector, FMath::DegreesToRadians(Pitch)) * Wanted;
	Wanted.Normalize();
}

void ABSInspectStage::Flip() { Turn(180.f, 0.f); }

void ABSInspectStage::Zoom(float Steps) { WantedZoom = FMath::Clamp(WantedZoom * FMath::Pow(0.9f, Steps), 0.45f, 1.5f); }

bool ABSInspectStage::IsShowingBack() const { return Pivot->GetComponentQuat().RotateVector(FrontAxis).X > 0.2; }

void ABSInspectStage::Advance(float DeltaTime)
{
	const float Step = FMath::Min(DeltaTime, 0.05f);
	Pivot->SetRelativeRotation(FMath::QInterpTo(Pivot->GetRelativeRotation().Quaternion(), Wanted, Step, 10.f)); // VERIFY-UE58: FQuat overload
	ZoomFactor = FMath::FInterpTo(ZoomFactor, WantedZoom, Step, 8.f);
	Camera->SetRelativeLocation(FVector(-BaseDistance * ZoomFactor, 0.0, 0.0));
	Camera->CaptureSceneDeferred();
}

// ---- Widget ---------------------------------------------------------------------------------------------------

class SBSTargetImage : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SBSTargetImage) {}
	SLATE_END_ARGS()

	void Construct(const FArguments&, const FSlateBrush* InBrush)
	{
		Brush = InBrush;
		SetCanTick(false);
	}

	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1.0, 1.0); }

	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& Geometry, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool) const override
	{
		if (Brush && Brush->GetResourceObject())
		{
			FSlateDrawElement::MakeBox(Out, static_cast<uint32>(Layer), Geometry.ToPaintGeometry(), Brush, ESlateDrawEffect::IgnoreTextureAlpha, Style.GetColorAndOpacityTint());
		}
		return Layer;
	}

private:
	const FSlateBrush* Brush = nullptr;
};

TSharedRef<SWidget> UBSTargetImage::RebuildWidget()
{
	Image = SNew(SBSTargetImage, &Brush);
	return Image.ToSharedRef();
}

void UBSTargetImage::SetTarget(UTextureRenderTarget2D* InTarget)
{
	Brush.DrawAs = ESlateBrushDrawType::Image;
	Brush.SetResourceObject(InTarget);
	if (InTarget) { Brush.ImageSize = FVector2f(static_cast<float>(InTarget->SizeX), static_cast<float>(InTarget->SizeY)); }
}

void UBSTargetImage::ReleaseSlateResources(bool bReleaseChildren)
{
	Super::ReleaseSlateResources(bReleaseChildren);
	Image.Reset();
}

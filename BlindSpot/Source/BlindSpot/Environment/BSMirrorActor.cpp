#include "Environment/BSMirrorActor.h"

#include "BlindSpot.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "Environment/BSCaptureFigure.h"
#include "Interaction/BSWorldHelpers.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Player/BSPlayerCharacter.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

namespace BSMirrorTuning
{
	/** 48 frames of 768 x 512 x 4 bytes are about 75 MB. */
	constexpr int32 MaxFrames = 48;
	const FName TextureParameter(TEXT("ReflectionTexture"));
}

ABSMirrorActor::ABSMirrorActor()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	// After the camera has been placed for this frame.
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;

	MirrorMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(TEXT("/Game/BlindSpot/Materials/M_Mirror.M_Mirror")));

	MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	MeshComponent->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
	MeshComponent->SetCanEverAffectNavigation(false);
	SetRootComponent(MeshComponent);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
	Glass = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Glass"));
	Glass->SetupAttachment(MeshComponent);
	Glass->SetStaticMesh(Plane.Object);
	Glass->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	Glass->SetCastShadow(false);
	Glass->SetVisibility(false);

	Capture = CreateDefaultSubobject<USceneCaptureComponent2D>(TEXT("Capture"));
	Capture->SetupAttachment(MeshComponent);
	Capture->bCaptureEveryFrame = false;
	Capture->bCaptureOnMovement = false;
	Capture->bAlwaysPersistRenderingState = true;
	Capture->CaptureSource = ESceneCaptureSource::SCS_FinalColorLDR;
	Capture->MaxViewDistanceOverride = 4000.f;
	Capture->ShowFlags.SetMotionBlur(false);
	Capture->ShowFlags.SetTemporalAA(false);
	// VERIFY-UE58: scene captures accept an off-centre custom projection with reversed, infinite Z.
	Capture->bUseCustomProjectionMatrix = true;
}

void ABSMirrorActor::ResolveGlass(FVector& OutCenter, FVector2D& OutSize) const
{
	const UStaticMesh* Frame = MeshComponent->GetStaticMesh();
	const FBox Box = Frame ? Frame->GetBoundingBox() : FBox(FVector(-30.0, 0.0, -40.0), FVector(30.0, 2.0, 40.0));
	OutSize = GlassSize.IsNearlyZero() ? FVector2D(Box.GetSize().X, Box.GetSize().Z) * 0.9 : GlassSize;
	OutCenter = GlassCenter.IsNearlyZero() ? FVector(Box.GetCenter().X, Box.Max.Y + 0.3, Box.GetCenter().Z) : GlassCenter;
}

void ABSMirrorActor::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(MeshComponent, Mesh);
	FVector Center;
	FVector2D Size;
	ResolveGlass(Center, Size);
	Glass->SetRelativeLocation(Center);
	// Local X along the wall, local Z out of it, local Y (texture V) downwards.
	Glass->SetRelativeRotation(FRotationMatrix::MakeFromXZ(FVector::ForwardVector, FVector::RightVector).Rotator());
	// The capture looks out of the mirror, so its left edge lies at +X: flip U.
	Glass->SetRelativeScale3D(FVector(-Size.X / 100.0, Size.Y / 100.0, 1.0));
}

void ABSMirrorActor::BeginPlay()
{
	Super::BeginPlay();
	UMaterialInterface* Material = MirrorMaterial.IsNull() ? nullptr : MirrorMaterial.LoadSynchronous();
	if (!Material)
	{
		UE_LOG(LogBlindSpot, Warning, TEXT("%s: mirror material %s is missing, the glass stays blank."), *GetName(), *MirrorMaterial.ToString());
		return;
	}
	Glass->SetMaterial(0, Material);
	Surface = Glass->CreateAndSetMaterialInstanceDynamic(0);
	Glass->SetVisibility(true);
	Capture->HiddenActors.AddUnique(this);
	SetActorTickInterval(1.f / FMath::Clamp(FramesPerSecond, 5.f, 60.f));
	GetWorldTimerManager().SetTimer(PollTimer, this, &ABSMirrorActor::Poll, 0.15f, true);
}

void ABSMirrorActor::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	HideFigure();
	Super::EndPlay(EndPlayReason);
}

void ABSMirrorActor::AllocateFrames()
{
	const int32 Wanted = FMath::Clamp(FMath::CeilToInt(DelaySeconds * FMath::Clamp(FramesPerSecond, 5.f, 60.f)) + 1, 1, BSMirrorTuning::MaxFrames);
	if (Targets.Num() == Wanted) { return; }
	FVector Center;
	FVector2D Size;
	ResolveGlass(Center, Size);
	const double Longer = FMath::Max(Size.X, Size.Y);
	const int32 Width = FMath::Max(32, FMath::RoundToInt32(PixelCount * Size.X / Longer));
	const int32 Height = FMath::Max(32, FMath::RoundToInt32(PixelCount * Size.Y / Longer));
	while (Targets.Num() < Wanted)
	{
		UTextureRenderTarget2D* Target = NewObject<UTextureRenderTarget2D>(this, NAME_None, RF_Transient);
		Target->RenderTargetFormat = RTF_RGBA8_SRGB;
		Target->ClearColor = FLinearColor::Black;
		Target->InitAutoFormat(Width, Height);
		Target->UpdateResourceImmediate(true);
		Targets.Add(Target);
	}
	for (int32 Index = Wanted; Index < Targets.Num(); ++Index) { Targets[Index]->ReleaseResource(); }
	Targets.SetNum(Wanted);
	Frames.Reset();
	Frames.SetNum(Wanted);
	WriteIndex = 0;
	ShownIndex = INDEX_NONE;
}

void ABSMirrorActor::Poll()
{
	FVector Eye;
	FRotator View;
	const FVector Center = Glass->GetComponentLocation();
	const bool bNow = BSWorld::GetPlayerView(this, Eye, View)
		&& FVector::DotProduct(Eye - Center, GetActorRightVector()) > 2.0
		&& BSWorld::IsPlayerFacing(this, Center, ActiveDistance, 0.25f)
		&& Glass->WasRecentlyRendered(0.5f);
	// Turning round finds nobody there.
	if (bFigure && !BSWorld::IsPlayerFacing(this, Center, ActiveDistance * 1.2f, 0.2f)) { HideFigure(); }
	if (bNow == bWatched) { return; }
	bWatched = bNow;
	if (bWatched) { AllocateFrames(); }
	SetActorTickEnabled(bWatched);
}

bool ABSMirrorActor::PlaceCapture(const FVector& Eye)
{
	FVector LocalCenter;
	FVector2D Size;
	ResolveGlass(LocalCenter, Size);
	const FVector Scale = GetActorScale3D().GetAbs();
	const double HalfWidth = Size.X * 0.5 * Scale.X;
	const double HalfHeight = Size.Y * 0.5 * Scale.Z;

	const FVector Center = Glass->GetComponentLocation();
	const FVector Normal = GetActorRightVector();
	const FVector Up = GetActorUpVector();
	const FVector Right = -GetActorForwardVector();
	const double Distance = FVector::DotProduct(Eye - Center, Normal);
	if (Distance < 2.0) { return false; }

	const FVector Reflected = Eye - Normal * (2.0 * Distance);
	const FVector ToCenter = Center - Reflected;
	// Near plane = the mirror itself, so its rectangle is the frustum's cross-section there.
	const double Near = Distance;
	const double Left = FVector::DotProduct(ToCenter, Right) - HalfWidth;
	const double RightEdge = Left + HalfWidth * 2.0;
	const double Bottom = FVector::DotProduct(ToCenter, Up) - HalfHeight;
	const double Top = Bottom + HalfHeight * 2.0;

	Capture->SetWorldLocationAndRotation(Reflected, FRotationMatrix::MakeFromXZ(Normal, Up).Rotator());
	Capture->CustomProjectionMatrix = FMatrix(
		FPlane(2.0 * Near / (RightEdge - Left), 0.0, 0.0, 0.0),
		FPlane(0.0, 2.0 * Near / (Top - Bottom), 0.0, 0.0),
		FPlane(-(RightEdge + Left) / (RightEdge - Left), -(Top + Bottom) / (Top - Bottom), 0.0, 1.0),
		FPlane(0.0, 0.0, Near, 0.0));
	Capture->FOVAngle = static_cast<float>(FMath::Clamp(FMath::RadiansToDegrees(2.0 * FMath::Atan(HalfWidth / Near)), 10.0, 150.0));
	return true;
}

void ABSMirrorActor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	FVector Eye;
	FRotator View;
	// Horror events write DelaySeconds directly.
	AllocateFrames();
	if (!BSWorld::GetPlayerView(this, Eye, View) || !PlaceCapture(Eye)) { return; }
	const double Now = GetWorld()->GetTimeSeconds();
	Capture->TextureTarget = Targets[WriteIndex];
	Capture->CaptureScene();
	Frames[WriteIndex].Time = Now;
	WriteIndex = (WriteIndex + 1) % Targets.Num();
	ShowDelayedFrame(Now);
}

void ABSMirrorActor::ShowDelayedFrame(double Now)
{
	// Newest frame that is old enough; until there is one, the oldest.
	int32 Best = INDEX_NONE;
	int32 Oldest = INDEX_NONE;
	for (int32 Index = 0; Index < Frames.Num(); ++Index)
	{
		if (Frames[Index].Time < 0.0) { continue; }
		if (Oldest == INDEX_NONE || Frames[Index].Time < Frames[Oldest].Time) { Oldest = Index; }
		if (Frames[Index].Time <= Now - DelaySeconds && (Best == INDEX_NONE || Frames[Index].Time > Frames[Best].Time)) { Best = Index; }
	}
	const int32 Chosen = Best != INDEX_NONE ? Best : Oldest;
	if (Chosen == INDEX_NONE || Chosen == ShownIndex || !Surface) { return; }
	ShownIndex = Chosen;
	Surface->SetTextureParameterValue(BSMirrorTuning::TextureParameter, Targets[Chosen]);
}

void ABSMirrorActor::SetDelay(float NewDelaySeconds)
{
	DelaySeconds = FMath::Clamp(NewDelaySeconds, 0.f, 2.f);
	if (bWatched) { AllocateFrames(); }
}

bool ABSMirrorActor::ShowFigureBehindPlayer(float Seconds, float Distance)
{
	const ABSPlayerCharacter* Player = BSWorld::GetPlayer(this);
	if (bFigure || !bWatched || !Player || !BSCaptureFigure::Show(this, BSCaptureFigure::BehindPawn(*Player, Distance))) { return false; }
	bFigure = true;
	GetWorldTimerManager().SetTimer(FigureTimer, this, &ABSMirrorActor::HideFigure, FMath::Max(Seconds, 0.1f), false);
	OnFigureChanged.Broadcast(true);
	return true;
}

void ABSMirrorActor::HideFigure()
{
	if (!bFigure) { return; }
	bFigure = false;
	GetWorldTimerManager().ClearTimer(FigureTimer);
	BSCaptureFigure::Hide(this);
	OnFigureChanged.Broadcast(false);
}

void ABSMirrorActor::CaptureState_Implementation(FBSActorState& OutState) const
{
	BSState::SetFloat(OutState, TEXT("Delay"), DelaySeconds);
}

void ABSMirrorActor::RestoreState_Implementation(const FBSActorState& State)
{
	SetDelay(BSState::GetFloat(State, TEXT("Delay"), DelaySeconds));
}

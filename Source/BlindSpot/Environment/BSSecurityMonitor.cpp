#include "Environment/BSSecurityMonitor.h"

#include "CollisionQueryParams.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "Environment/BSCaptureFigure.h"
#include "Environment/BSExposureSubsystem.h"
#include "Environment/BSPowerSubsystem.h"
#include "Environment/BSSecurityCamera.h"
#include "Horror/BSSceneIndex.h"
#include "Interaction/BSWorldHelpers.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Player/BSPlayerCharacter.h"
#include "Engine/Texture.h"
#include "TimerManager.h"
#include "UI/BSLocalization.h"
#include "UObject/ConstructorHelpers.h"

namespace BSMonitorTuning
{
	constexpr float PollInterval = 0.2f;
	/** A camera counts as watched after this long. */
	constexpr float SeenSeconds = 0.8f;
	constexpr float UnlitButton = 0.06f;
	constexpr float GlowLumens = 9.f;
	const FName TextureParameter(TEXT("ScreenTexture"));
	/** Emission map of the project's general masters. */
	const FName EmissiveTexture(TEXT("E"));
	const FName StaticParameter(TEXT("StaticAmount"));
	const FName EmissiveParameter(TEXT("EmissiveStrength"));
}

ABSSecurityMonitor::ABSSecurityMonitor()
{
	ScreenMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(TEXT("/Game/BlindSpot/Materials/M_Screen.M_Screen")));
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	MeshComponent->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
	MeshComponent->SetCanEverAffectNavigation(false);
	SetRootComponent(MeshComponent);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
	ScreenPlane = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ScreenPlane"));
	ScreenPlane->SetupAttachment(MeshComponent);
	ScreenPlane->SetStaticMesh(Plane.Object);
	ScreenPlane->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	ScreenPlane->SetCastShadow(false);
	ScreenPlane->SetVisibility(false);

	ScreenGlow = CreateDefaultSubobject<UPointLightComponent>(TEXT("ScreenGlow"));
	ScreenGlow->SetupAttachment(MeshComponent);
	ScreenGlow->SetIntensityUnits(ELightUnits::Lumens);
	ScreenGlow->SetLightColor(FLinearColor(0.62f, 0.78f, 1.f));
	ScreenGlow->SetAttenuationRadius(260.f);
	ScreenGlow->SetSourceRadius(14.f);
	ScreenGlow->SetCastShadows(false);

	SelectorComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Selector"));
	SelectorComponent->SetupAttachment(MeshComponent);
	SelectorComponent->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
	SelectorComponent->SetCanEverAffectNavigation(false);

	for (int32 Button = 0; Button < ButtonCount; ++Button)
	{
		UStaticMeshComponent* Cap = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Button%d"), Button + 1));
		Cap->SetupAttachment(SelectorComponent);
		Cap->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
		Buttons.Add(Cap);

		UBoxComponent* Zone = CreateDefaultSubobject<UBoxComponent>(*FString::Printf(TEXT("ButtonZone%d"), Button + 1));
		Zone->SetupAttachment(SelectorComponent);
		Zone->SetBoxExtent(FVector(2.2, 1.6, 2.2));
		Zone->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		Zone->SetCollisionObjectType(ECC_WorldDynamic);
		Zone->SetCollisionResponseToAllChannels(ECR_Ignore);
		Zone->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		Zone->SetGenerateOverlapEvents(false);
		Zone->SetCanEverAffectNavigation(false);
		ButtonZones.Add(Zone);
	}
}

FVector ABSSecurityMonitor::ButtonLocation(int32 Button) const
{
	if (ButtonOffsets.IsValidIndex(Button)) { return ButtonOffsets[Button]; }
	const FName Socket(*FString::Printf(TEXT("Button_%d"), Button + 1));
	if (SelectorComponent->DoesSocketExist(Socket)) { return SelectorComponent->GetSocketTransform(Socket, RTS_Component).GetLocation(); }
	const UStaticMesh* Box = SelectorComponent->GetStaticMesh();
	const FBox Bounds = Box ? Box->GetBoundingBox() : FBox(FVector(-17.0, -12.0, 0.0), FVector(17.0, 12.0, 9.0));
	// Four in a row on the left, the sequence switch apart on the right.
	const double Across[ButtonCount] = { 0.17, 0.31, 0.45, 0.59, 0.84 };
	return FVector(FMath::Lerp(Bounds.Min.X, Bounds.Max.X, Across[Button]), Bounds.Max.Y, FMath::Lerp(Bounds.Min.Z, Bounds.Max.Z, 0.45));
}

void ABSSecurityMonitor::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(MeshComponent, Mesh);
	BSWorld::ApplyMesh(SelectorComponent, SelectorMesh);
	SelectorComponent->SetRelativeLocationAndRotation(SelectorOffset, SelectorRotation);
	for (int32 Button = 0; Button < ButtonCount; ++Button)
	{
		const bool bOwnMesh = Button == SequenceButton && !SequenceButtonMesh.IsNull();
		BSWorld::ApplyMesh(Buttons[Button], bOwnMesh ? SequenceButtonMesh : ButtonMesh);
		Buttons[Button]->SetRelativeLocation(ButtonLocation(Button));
		ButtonZones[Button]->SetRelativeLocation(ButtonLocation(Button));
	}
	// Engine plane: U along +X, V along +Y, normal +Z. Stood up it faces +Y with U from left to right for the viewer.
	ScreenPlane->SetRelativeLocation(ScreenOffset);
	ScreenPlane->SetRelativeRotation(FRotationMatrix::MakeFromXZ(FVector::ForwardVector, FVector::RightVector).Rotator());
	ScreenPlane->SetRelativeScale3D(FVector(ScreenSize.X / 100.0, ScreenSize.Y / 100.0, 1.0));
	ScreenGlow->SetRelativeLocation(ScreenOffset + FVector(0.0, 16.0, 0.0));
	ScreenGlow->SetIntensity(BSMonitorTuning::GlowLumens * UBSExposureSubsystem::LitScale(this));
}

void ABSSecurityMonitor::BeginPlay()
{
	Super::BeginPlay();
	const float ExposureScale = UBSExposureSubsystem::LitScale(this);
	ScreenGlow->SetIntensity(BSMonitorTuning::GlowLumens * ExposureScale);
	bool bProjectScreen = false;
	Screen = BSWorld::FindTextureMaterial(MeshComponent, BSMonitorTuning::TextureParameter);
	if (Screen) { ScreenTextureParameter = BSMonitorTuning::TextureParameter; }
	else { UseEmissiveSlot(); }
	if (!Screen && !ScreenMaterial.IsNull())
	{
		if (UMaterialInterface* Material = ScreenMaterial.LoadSynchronous())
		{
			ScreenPlane->SetMaterial(0, Material);
			ScreenPlane->SetVisibility(true);
			bProjectScreen = true;
			Screen = ScreenPlane->CreateAndSetMaterialInstanceDynamic(0);
			UTexture* Unused = nullptr;
			const bool bOwnParameter = Material->GetTextureParameterValue(FHashedMaterialParameterInfo(BSMonitorTuning::TextureParameter), Unused);
			ScreenTextureParameter = bOwnParameter ? BSMonitorTuning::TextureParameter : BSMonitorTuning::EmissiveTexture;
		}
	}
	if (Screen) { Screen->GetScalarParameterValue(FHashedMaterialParameterInfo(BSMonitorTuning::EmissiveParameter), ScreenEmissive); }
	// A screen material on the mesh was made for its map; the shared master is not.
	if (bProjectScreen) { ScreenEmissive *= ExposureScale; }

	for (int32 Button = 0; Button < ButtonCount; ++Button)
	{
		const int32 Before = ButtonMaterials.Num();
		BSWorld::CollectScalarMaterials(Buttons[Button], BSMonitorTuning::EmissiveParameter, ButtonMaterials, ButtonEmissive);
		for (int32 Added = Before; Added < ButtonMaterials.Num(); ++Added) { ButtonOfMaterial.Add(Button); }
	}
	SecondsSeen.SetNumZeroed(CameraIds.Num());

	UBSPowerSubsystem* Power = BSWorld::WorldSubsystem<UBSPowerSubsystem>(this);
	if (Power) { Power->OnCircuitChanged.AddDynamic(this, &ABSSecurityMonitor::HandleCircuitChanged); }
	bPowered = !Power || Circuit.IsNone() || Power->IsCircuitPowered(Circuit);
	ApplyScreen();
	ApplyButtons();
	GetWorldTimerManager().SetTimer(PollTimer, this, &ABSSecurityMonitor::Poll, BSMonitorTuning::PollInterval, true);
}

void ABSSecurityMonitor::UseEmissiveSlot()
{
	const TArray<FName> Slots = MeshComponent->GetMaterialSlotNames();
	for (int32 Slot = 0; Slot < MeshComponent->GetNumMaterials(); ++Slot)
	{
		const UMaterialInterface* Material = MeshComponent->GetMaterial(Slot);
		UTexture* Unused = nullptr;
		if (!Material || !Material->GetTextureParameterValue(FHashedMaterialParameterInfo(BSMonitorTuning::EmissiveTexture), Unused)) { continue; }
		// The casing has the same parameter; only the picture tube may show the feed.
		if (!Material->GetName().Contains(TEXT("Screen")) && !(Slots.IsValidIndex(Slot) && Slots[Slot].ToString().Contains(TEXT("Screen")))) { continue; }
		Screen = MeshComponent->CreateAndSetMaterialInstanceDynamic(Slot);
		ScreenTextureParameter = BSMonitorTuning::EmissiveTexture;
		return;
	}
}

void ABSSecurityMonitor::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	ReleaseCamera();
	if (UAudioComponent* Sound = Hum.Get()) { Sound->Stop(); }
	Super::EndPlay(EndPlayReason);
}

void ABSSecurityMonitor::HandleCircuitChanged(FName ChangedCircuit, bool bNowPowered)
{
	if (ChangedCircuit != Circuit || Circuit.IsNone()) { return; }
	const UBSPowerSubsystem* Power = BSWorld::WorldSubsystem<UBSPowerSubsystem>(this);
	const float Delay = bNowPowered ? 0.6f : (Power ? Power->GetShutdownDelay(Circuit, GetActorLocation()) : 0.f);
	GetWorldTimerManager().SetTimer(PowerTimer, this, &ABSSecurityMonitor::UpdatePower, FMath::Max(Delay, 0.01f), false);
}

void ABSSecurityMonitor::UpdatePower()
{
	const UBSPowerSubsystem* Power = BSWorld::WorldSubsystem<UBSPowerSubsystem>(this);
	const bool bNow = !Power || Power->IsCircuitPowered(Circuit);
	if (bNow == bPowered) { return; }
	bPowered = bNow;
	if (bPowered)
	{
		BSWorld::PlayCueAttached(this, TEXT("Monitor_On"), MeshComponent);
		BurstStatic(1.f);
	}
	else
	{
		if (bFigureShown) { FinishReveal(); }
		ReleaseCamera();
		bWatched = false;
	}
	ApplyScreen();
	ApplyButtons();
}

void ABSSecurityMonitor::Poll()
{
	const FVector Center = GetActorTransform().TransformPosition(ScreenOffset);
	FVector ViewLocation;
	FRotator ViewRotation;
	const bool bInFront = BSWorld::GetPlayerView(this, ViewLocation, ViewRotation)
		&& FVector::DotProduct(ViewLocation - Center, GetActorRightVector()) > 0.0;
	const bool bNow = bPowered && bInFront && BSWorld::IsPlayerFacing(this, Center, WatchDistance, 0.6f);

	if (bNow != bWatched)
	{
		bWatched = bNow;
		if (bWatched)
		{
			ShowCamera(CameraIndex);
			Hum = BSWorld::PlayCueAttached(this, TEXT("Amb_Electric"), MeshComponent);
		}
		else
		{
			ReleaseCamera();
			if (UAudioComponent* Sound = Hum.Get()) { Sound->FadeOut(0.5f, 0.f); }
			Hum = nullptr;
		}
	}

	if (bFigureShown)
	{
		RevealTime += BSMonitorTuning::PollInterval;
		// Turning round: there is nobody, and the picture is gone when he looks back.
		if (!BSWorld::IsPlayerFacing(this, Center, WatchDistance * 1.5f, 0.35f) || RevealTime > RevealSeconds) { FinishReveal(); }
		return;
	}
	if (!bWatched || !ActiveCamera) { return; }
	if (SecondsSeen.IsValidIndex(CameraIndex)) { SecondsSeen[CameraIndex] += BSMonitorTuning::PollInterval; }
	if (bRevealMonitor && !bRevealed && CameraIndex == 0 && StaticAmount < 0.1f && HasSeenAllCameras() && !TriggerReveal())
	{
		// The story waits for this flag: without a figure to show, a long look at the empty room has to do.
		FailedReveal += BSMonitorTuning::PollInterval;
		if (FailedReveal > 3.f)
		{
			bRevealed = true;
			BurstStatic(1.f);
			BSWorld::SetStoryFlag(this, BSFlags::CameraReveal);
			OnReveal.Broadcast();
			OnRevealFinished.Broadcast();
		}
	}
}

bool ABSSecurityMonitor::HasSeenAllCameras() const
{
	bool bAny = false;
	for (int32 Index = 0; Index < CameraIds.Num(); ++Index)
	{
		// A camera missing from the map cannot be watched and must not block the story.
		if (!ABSSecurityCamera::Find(this, CameraIds[Index])) { continue; }
		bAny = true;
		if (!SecondsSeen.IsValidIndex(Index) || SecondsSeen[Index] < BSMonitorTuning::SeenSeconds) { return false; }
	}
	return bAny;
}

void ABSSecurityMonitor::ShowCamera(int32 Index)
{
	ReleaseCamera();
	CameraIndex = CameraIds.IsEmpty() ? 0 : FMath::Clamp(Index, 0, CameraIds.Num() - 1);
	if (!bPowered || !bWatched || !CameraIds.IsValidIndex(CameraIndex)) { return; }
	ActiveCamera = ABSSecurityCamera::Find(this, CameraIds[CameraIndex]);
	if (ActiveCamera)
	{
		ActiveCamera->AddWatcher(this);
		if (Screen) { Screen->SetTextureParameterValue(ScreenTextureParameter, ActiveCamera->GetFeed()); }
	}
	ApplyScreen();
}

void ABSSecurityMonitor::ReleaseCamera()
{
	if (ActiveCamera) { ActiveCamera->RemoveWatcher(this); }
	ActiveCamera = nullptr;
}

void ABSSecurityMonitor::SelectCamera(int32 Index)
{
	if (!CameraIds.IsValidIndex(Index) || bFigureShown) { return; }
	const bool bChanged = Index != CameraIndex;
	ShowCamera(Index);
	ApplyButtons();
	if (bChanged)
	{
		BurstStatic(0.8f);
		OnCameraChanged.Broadcast(CameraIds[CameraIndex]);
	}
}

void ABSSecurityMonitor::SetSequence(bool bOn)
{
	bSequence = bOn;
	FTimerManager& Timers = GetWorldTimerManager();
	if (bOn) { Timers.SetTimer(SequenceTimer, this, &ABSSecurityMonitor::NextInSequence, FMath::Max(SequenceSeconds, 1.f), true); }
	else { Timers.ClearTimer(SequenceTimer); }
	ApplyButtons();
}

void ABSSecurityMonitor::NextInSequence()
{
	// Pictures only change in front of somebody, otherwise the first camera could be missed for ever.
	if (bPowered && bWatched && CameraIds.Num() > 0) { SelectCamera((CameraIndex + 1) % CameraIds.Num()); }
}

bool ABSSecurityMonitor::TriggerReveal()
{
	const ABSPlayerCharacter* Player = BSWorld::GetPlayer(this);
	if (bRevealed || bFigureShown || !bPowered || !Player || CameraIds.IsEmpty()) { return false; }
	if (CameraIndex != 0 || !ActiveCamera) { SelectCamera(0); }

	FTransform Place;
	UBSSceneIndex* Markers = UBSSceneIndex::Get(this);
	if (!Markers || !Markers->GetMarker(RevealMarker, Place)) { Place = BSCaptureFigure::BehindPawn(*Player, 125.f); }
	if (!BSCaptureFigure::Show(this, Place)) { return false; }

	bFigureShown = true;
	bRevealed = true;
	RevealTime = 0.f;
	SetSequence(false);
	BurstStatic(0.35f);
	BSWorld::SetStoryFlag(this, BSFlags::CameraReveal);
	OnReveal.Broadcast();
	return true;
}

void ABSSecurityMonitor::FinishReveal()
{
	bFigureShown = false;
	BSCaptureFigure::Hide(this);
	BurstStatic(1.f);
	OnRevealFinished.Broadcast();
}

void ABSSecurityMonitor::BurstStatic(float Amount)
{
	StaticAmount = FMath::Max(StaticAmount, Amount);
	SetActorTickEnabled(true);
	ApplyScreen();
}

void ABSSecurityMonitor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	StaticAmount = FMath::FInterpConstantTo(StaticAmount, 0.f, DeltaSeconds, 2.4f);
	ApplyScreen();
	if (StaticAmount <= 0.f) { SetActorTickEnabled(false); }
}

void ABSSecurityMonitor::ApplyScreen()
{
	// Snow never clears on a camera that does not exist.
	const bool bNoSignal = bWatched && !ActiveCamera;
	if (Screen)
	{
		Screen->SetScalarParameterValue(BSMonitorTuning::StaticParameter, bNoSignal ? 1.f : FMath::Max(StaticAmount, 0.06f));
		// Snow needs StaticAmount in the material; the brightness jumps with any material.
		const float Jump = StaticAmount > 0.f ? FMath::FRandRange(1.f - 0.7f * FMath::Min(StaticAmount, 1.f), 1.f) : 1.f;
		Screen->SetScalarParameterValue(BSMonitorTuning::EmissiveParameter, bPowered && !(bNoSignal && ScreenTextureParameter == BSMonitorTuning::EmissiveTexture) ? ScreenEmissive * Jump : 0.f);
	}
	ScreenGlow->SetVisibility(bPowered);
}

void ABSSecurityMonitor::ApplyButtons()
{
	for (int32 Index = 0; Index < ButtonMaterials.Num(); ++Index)
	{
		const int32 Button = ButtonOfMaterial[Index];
		const bool bLit = bPowered && (Button == SequenceButton ? bSequence : Button == CameraIndex);
		ButtonMaterials[Index]->SetScalarParameterValue(BSMonitorTuning::EmissiveParameter, ButtonEmissive[Index] * (bLit ? 1.f : (bPowered ? BSMonitorTuning::UnlitButton : 0.f)));
	}
	for (int32 Button = 0; Button < Buttons.Num(); ++Button)
	{
		Buttons[Button]->SetRelativeLocation(ButtonLocation(Button) - FVector(0.0, Button == PressedButton ? 0.35 : 0.0, 0.0));
	}
}

bool ABSSecurityMonitor::IsButtonUsable(int32 Button) const
{
	return Button == SequenceButton ? CameraIds.Num() > 1 : CameraIds.IsValidIndex(Button);
}

int32 ABSSecurityMonitor::AimedButton(const APawn* User) const
{
	if (!User || !SelectorComponent->GetStaticMesh()) { return INDEX_NONE; }
	const FVector Start = User->GetPawnViewLocation();
	const FVector Direction = User->GetViewRotation().Vector();
	int32 Best = INDEX_NONE;
	// Small targets: the nearest button within three degrees counts.
	double BestDot = FMath::Cos(FMath::DegreesToRadians(3.0));
	for (int32 Button = 0; Button < ButtonZones.Num(); ++Button)
	{
		const double Dot = FVector::DotProduct((ButtonZones[Button]->GetComponentLocation() - Start).GetSafeNormal(), Direction);
		if (IsButtonUsable(Button) && Dot > BestDot)
		{
			Best = Button;
			BestDot = Dot;
		}
	}
	return Best;
}

bool ABSSecurityMonitor::CanInteract_Implementation(APawn* InstigatorPawn) const
{
	return bPowered && !bFigureShown && !CameraIds.IsEmpty() && Super::CanInteract_Implementation(InstigatorPawn);
}

FText ABSSecurityMonitor::GetInteractionText_Implementation(APawn* InstigatorPawn) const
{
	const int32 Button = AimedButton(InstigatorPawn);
	if (Button == INDEX_NONE) { return BSLoc::Text(TEXT("Prompt_NextCamera")); }
	if (Button == SequenceButton) { return BSLoc::Text(TEXT("Prompt_CameraSequence")); }
	FFormatOrderedArguments Arguments;
	Arguments.Add(FText::AsNumber(Button + 1));
	return BSLoc::Format(TEXT("Prompt_CameraNumber"), Arguments);
}

void ABSSecurityMonitor::BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit)
{
	const int32 Button = AimedButton(InstigatorPawn);
	if (Button == INDEX_NONE)
	{
		SetSequence(false);
		PressButton((CameraIndex + 1) % CameraIds.Num());
		return;
	}
	PressButton(Button);
}

void ABSSecurityMonitor::PressButton(int32 Button)
{
	PressedButton = Button;
	GetWorldTimerManager().SetTimer(ButtonTimer, this, &ABSSecurityMonitor::ReleaseButton, 0.14f, false);
	BSWorld::PlayCueAttached(this, TEXT("Flashlight_Click"), SelectorComponent);
	if (Button == SequenceButton)
	{
		SetSequence(!bSequence);
		return;
	}
	SetSequence(false);
	SelectCamera(Button);
}

void ABSSecurityMonitor::ReleaseButton()
{
	PressedButton = INDEX_NONE;
	ApplyButtons();
}

bool ABSSecurityMonitor::GetHandTarget_Implementation(FTransform& OutTransform) const
{
	const int32 Button = AimedButton(BSWorld::GetPlayer(this));
	if (Button == INDEX_NONE) { return false; }
	OutTransform = FTransform((-GetActorRightVector()).Rotation(), ButtonZones[Button]->GetComponentLocation() + GetActorRightVector() * 2.0);
	return true;
}

void ABSSecurityMonitor::CaptureState_Implementation(FBSActorState& OutState) const
{
	BSState::SetInt(OutState, TEXT("Camera"), CameraIndex);
	BSState::SetBool(OutState, TEXT("Revealed"), bRevealed);
}

void ABSSecurityMonitor::RestoreState_Implementation(const FBSActorState& State)
{
	CameraIndex = FMath::Clamp(BSState::GetInt(State, TEXT("Camera"), 0), 0, FMath::Max(CameraIds.Num() - 1, 0));
	bRevealed = BSState::GetBool(State, TEXT("Revealed"), bRevealed);
	ApplyButtons();
}

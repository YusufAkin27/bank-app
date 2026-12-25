#include "Player/BSFlashlightComponent.h"

#include "AI/BSNoiseSystem.h"
#include "Audio/BSAudioSubsystem.h"
#include "BlindSpot.h"
#include "CollisionQueryParams.h"
#include "Components/AudioComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/BSProjectSettings.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureLightProfile.h"
#include "Engine/World.h"
#include "Environment/BSExposureSubsystem.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Inventory/BSInventoryComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UI/BSSettingsSubsystem.h"

namespace BSTorch
{
	const FName FlashlightItem(TEXT("Flashlight"));
	const FName BatteryItem(TEXT("Battery"));
	const FName LensParameter(TEXT("EmissiveScale"));
	constexpr float NearlyFull = 0.95f;

	TAutoConsoleVariable<float> CVarIntensity(TEXT("bs.Flashlight.Intensity"), 1.f,
		TEXT("Extra multiplier on the flashlight beam; the exposure of the map is already matched."), ECVF_Default);
}

UBSFlashlightComponent::UBSFlashlightComponent()
	: Battery(BSLogic::BatteryParams(), FPlatformTime::Cycles())
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

USpotLightComponent* UBSFlashlightComponent::CreateLight(FName Name, float Inner, float Outer, float Radius, float Volumetric)
{
	USpotLightComponent* Light = NewObject<USpotLightComponent>(GetOwner(), Name, RF_Transient);
	Light->SetMobility(EComponentMobility::Movable);
	Light->SetupAttachment(this);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->bUseInverseSquaredFalloff = true;
	Light->SetIntensity(0.f);
	Light->SetInnerConeAngle(Inner);
	Light->SetOuterConeAngle(Outer);
	Light->SetAttenuationRadius(Radius);
	Light->SetUseTemperature(true);   // VERIFY-UE58
	Light->SetTemperature(FullTemperature);
	Light->SetSourceRadius(1.8f);
	Light->SetSoftSourceRadius(4.f);
	Light->SetCastShadows(true);
	Light->SetVolumetricScatteringIntensity(Volumetric);
	Light->SetVisibility(false);
	Light->RegisterComponent();
	return Light;
}

void UBSFlashlightComponent::BeginPlay()
{
	Super::BeginPlay();
	// The character places the camera in its own tick; reading it earlier would add a frame of lag.
	AddTickPrerequisiteActor(GetOwner());
	ExposureScale = UBSExposureSubsystem::DarkScale(this);

	CoreLight = CreateLight(TEXT("FlashlightCore"), CoreInnerAngle, CoreOuterAngle, Range, 0.7f);
	CoreLight->SetCastVolumetricShadow(true);

	if (UTextureLightProfile* Profile = UBSProjectSettings::Get()->FlashlightIES.LoadSynchronous())
	{
		// A measured profile already contains core and spill: one light, one shadow map.
		CoreLight->SetIESTexture(Profile);
		CoreLight->SetInnerConeAngle(SpillInnerAngle);
		CoreLight->SetOuterConeAngle(SpillOuterAngle);
	}
	else
	{
		SpillLight = CreateLight(TEXT("FlashlightSpill"), SpillInnerAngle, SpillOuterAngle, Range * 0.45f, 0.25f);
		// Wide and dim: a coarse shadow is enough and saves virtual shadow map pages.
		SpillLight->ShadowResolutionScale = 0.5f;
		SpillLight->MarkRenderStateDirty();
	}

	LoadMesh();
	RefreshVisibility();
}

void UBSFlashlightComponent::LoadMesh()
{
	const FBSItemRow* Row = UBSInventoryComponent::FindItem(BSTorch::FlashlightItem);
	UStaticMesh* Mesh = Row ? Row->Mesh.LoadSynchronous() : nullptr;
	if (!Mesh)
	{
		UE_LOG(LogBlindSpot, Warning, TEXT("No mesh for item 'Flashlight'; the light works without a visible torch."));
		return;
	}
	MeshComponent = NewObject<UStaticMeshComponent>(GetOwner(), TEXT("FlashlightMesh"), RF_Transient);
	MeshComponent->SetupAttachment(this);
	MeshComponent->SetStaticMesh(Mesh);
	MeshComponent->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	MeshComponent->SetCastShadow(false);
	MeshComponent->SetOnlyOwnerSee(true);
	MeshComponent->FirstPersonPrimitiveType = EFirstPersonPrimitiveType::FirstPerson;
	// Lens just behind the light source, so the beam appears to leave the mesh.
	const FBox MeshBox = Mesh->GetBoundingBox();
	MeshOffset = FVector(-MeshBox.Max.X - 1.5f, 0.f, 0.f);
	MeshComponent->SetRelativeLocation(MeshOffset);
	MeshComponent->SetVisibility(false);
	MeshComponent->RegisterComponent();

	// What mirrors and security cameras see in his hand.
	WorldMesh = NewObject<UStaticMeshComponent>(GetOwner(), TEXT("FlashlightWorldMesh"), RF_Transient);
	WorldMesh->SetupAttachment(MeshComponent);
	WorldMesh->SetStaticMesh(Mesh);
	WorldMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	WorldMesh->SetCastShadow(false);
	WorldMesh->SetOwnerNoSee(true);
	WorldMesh->SetVisibility(false);
	WorldMesh->RegisterComponent();

	for (int32 Index = 0; Index < MeshComponent->GetNumMaterials(); ++Index)
	{
		const UMaterialInterface* Material = MeshComponent->GetMaterial(Index);
		float Value = 0.f;
		if (Material && Material->GetScalarParameterValue(BSTorch::LensParameter, Value))
		{
			LensMaterial = MeshComponent->CreateDynamicMaterialInstance(Index);
			break;
		}
	}
}

void UBSFlashlightComponent::PlayCue(FName Cue) const
{
	const UGameInstance* GameInstance = GetWorld() ? GetWorld()->GetGameInstance() : nullptr;
	if (UBSAudioSubsystem* Audio = GameInstance ? GameInstance->GetSubsystem<UBSAudioSubsystem>() : nullptr)
	{
		Audio->PlayCue2D(Cue);
	}
}

void UBSFlashlightComponent::RefreshVisibility()
{
	const bool bHeld = bOwned && !bStowed;
	const bool bLit = bHeld && bOn && ReloadLeft <= 0.f && !Battery.IsEmpty();
	if (!bLit) { Output = 0.f; }
	if (CoreLight) { CoreLight->SetVisibility(bLit); }
	if (SpillLight) { SpillLight->SetVisibility(bLit); }
	if (MeshComponent) { MeshComponent->SetVisibility(bHeld, true); }
	if (LensMaterial && !bLit) { LensMaterial->SetScalarParameterValue(BSTorch::LensParameter, 0.f); }
	SetComponentTickEnabled(bHeld);
}

void UBSFlashlightComponent::SetOwned(bool bNewOwned)
{
	if (bOwned == bNewOwned) { return; }
	bOwned = bNewOwned;
	if (!bOwned)
	{
		bOn = false;
		ReloadLeft = 0.f;
	}
	bSnap = true;
	RefreshVisibility();
	OnBatteryChanged.Broadcast(Battery.GetCharge01());
}

void UBSFlashlightComponent::Toggle()
{
	if (!bOwned || bStowed || ReloadLeft > 0.f) { return; }
	PlayCue(TEXT("Flashlight_Click"));
	UBSNoiseSystem::MakeNoise(this, GetComponentLocation(), 0.03f, EBSNoiseType::Footstep, GetOwner());
	SetOn(!bOn);
}

void UBSFlashlightComponent::SetOn(bool bNewOn)
{
	if (bNewOn && !bOwned) { return; }
	bOn = bNewOn;
	RefreshVisibility();
	// Light up in this frame rather than after the next tick.
	if (bOn && CoreLight && CoreLight->IsVisible()) { UpdateLights(); }
}

bool UBSFlashlightComponent::ReloadBattery(float Seconds)
{
	if (!bOwned || bStowed || ReloadLeft > 0.f || Battery.GetCharge01() > BSTorch::NearlyFull) { return false; }
	UBSInventoryComponent* Inventory = GetOwner()->FindComponentByClass<UBSInventoryComponent>();
	if (!Inventory || !Inventory->RemoveItem(BSTorch::BatteryItem)) { return false; }

	ReloadLength = Seconds > 0.f ? FMath::Clamp(Seconds, 1.f, 4.f) : ReloadSeconds;
	ReloadLeft = ReloadLength;
	PlayCue(TEXT("Battery_Insert"));
	RefreshVisibility();
	return true;
}

void UBSFlashlightComponent::TriggerMalfunction(float Seconds)
{
	Battery.TriggerMalfunction(Seconds);
}

void UBSFlashlightComponent::SetBattery01(float Charge01)
{
	Battery.SetCharge(Charge01);
	LastBroadcast = Battery.GetCharge01();
	OnBatteryChanged.Broadcast(LastBroadcast);
	RefreshVisibility();
}

void UBSFlashlightComponent::SetStowed(bool bNewStowed)
{
	if (bStowed == bNewStowed) { return; }
	bStowed = bNewStowed;
	bSnap = true;
	RefreshVisibility();
}

void UBSFlashlightComponent::SetHandMotion(const FVector& Offset, const FRotator& Rotation)
{
	HandMotion = Offset;
	HandRotation = Rotation;
}

FVector UBSFlashlightComponent::GetBeamOrigin() const
{
	return GetComponentLocation();
}

FVector UBSFlashlightComponent::GetBeamDirection() const
{
	return GetComponentQuat().GetForwardVector();
}

FTransform UBSFlashlightComponent::GetGripTransform() const
{
	// Not read from the mesh: that may hang on the hand which is placed by this.
	return FTransform(MeshOffset) * GetComponentTransform();
}

void UBSFlashlightComponent::HoldInHand(USceneComponent* Arms, FName Socket, const FTransform& TorchInSocket)
{
	if (!MeshComponent || !Arms) { return; }
	MeshComponent->AttachToComponent(Arms, FAttachmentTransformRules::KeepRelativeTransform, Socket);
	MeshComponent->SetRelativeTransform(TorchInSocket);
}

bool UBSFlashlightComponent::IsIlluminating(const AActor* Actor) const
{
	if (!Actor || Output < 0.15f) { return false; }

	FVector Center, Extent;
	Actor->GetActorBounds(true, Center, Extent);
	const FVector Origin = GetBeamOrigin();
	const FVector ToActor = Center - Origin;
	const float Distance = ToActor.Size();
	if (Distance > Range || Distance < 1.f) { return false; }

	// Widen the cone by the angle the body itself covers.
	const float BodyAngle = FMath::RadiansToDegrees(FMath::Atan(FMath::Max(Extent.X, Extent.Y) / Distance));
	const float Angle = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(ToActor / Distance, GetBeamDirection()), -1.0, 1.0)));
	const float Cone = Distance < Range * 0.45f ? SpillOuterAngle * 0.6f : CoreOuterAngle;
	if (Angle > Cone + BodyAngle) { return false; }

	FCollisionQueryParams Params(SCENE_QUERY_STAT(BSFlashlightLOS), false, GetOwner());
	Params.AddIgnoredActor(Actor);
	for (const FVector& Target : { Center, Center + FVector(0.0, 0.0, Extent.Z * 0.7) })
	{
		if (!GetWorld()->LineTraceTestByChannel(Origin, Target, ECC_Visibility, Params)) { return true; }
	}
	return false;
}

void UBSFlashlightComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	if (ReloadLeft > 0.f)
	{
		ReloadLeft -= DeltaTime;
		if (ReloadLeft <= 0.f)
		{
			ReloadLeft = 0.f;
			Battery.Reload();
			LastBroadcast = 1.f;
			OnBatteryChanged.Broadcast(1.f);
			RefreshVisibility();
		}
	}

	const bool bLit = bOn && ReloadLeft <= 0.f;
	const bool bHadPower = !Battery.IsEmpty();
	Battery.Tick(DeltaTime, bLit);
	if (bHadPower && Battery.IsEmpty()) { RefreshVisibility(); }
	if (FMath::Abs(Battery.GetCharge01() - LastBroadcast) >= 0.01f || (bHadPower && Battery.IsEmpty()))
	{
		LastBroadcast = Battery.GetCharge01();
		OnBatteryChanged.Broadcast(LastBroadcast);
	}

	UpdateTransform(DeltaTime);
	if (bLit && !Battery.IsEmpty()) { UpdateLights(); }
}

void UBSFlashlightComponent::UpdateTransform(float DeltaTime)
{
	const USceneComponent* Camera = GetAttachParent();
	if (!Camera) { return; }

	const FTransform View = Camera->GetComponentTransform();
	const FVector ViewLocation = View.GetLocation();
	const FVector ViewForward = View.GetRotation().GetForwardVector();

	// Reloading lowers the torch out of view and back.
	const float ReloadDip = ReloadLeft > 0.f ? FMath::Sin(UE_PI * (1.f - ReloadLeft / ReloadLength)) : 0.f;
	FVector Wanted = View.TransformPositionNoScale(HandOffset + HandMotion + FVector(-6.f, 0.f, -16.f) * ReloadDip);

	// The source must never end up inside or behind a wall.
	FCollisionQueryParams Params(SCENE_QUERY_STAT(BSFlashlight), false, GetOwner());
	FHitResult Hit;
	if (GetWorld()->SweepSingleByChannel(Hit, ViewLocation, Wanted, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(4.f), Params))
	{
		Wanted = Hit.Location;
	}

	float NewDistance = Range;
	if (GetWorld()->LineTraceSingleByChannel(Hit, ViewLocation, ViewLocation + ViewForward * Range, ECC_Visibility, Params))
	{
		NewDistance = Hit.Distance;
	}
	const float Blend = bSnap ? 1.f : 1.f - FMath::Exp(-10.f * DeltaTime);
	HitDistance = FMath::Lerp(HitDistance, NewDistance, Blend);
	// Aim the off-centre hand at the point under the crosshair, but do not cross-eye at close range.
	ConvergeDistance = FMath::Clamp(HitDistance, 220.f, 1500.f);

	const FVector Aim = (ViewLocation + ViewForward * ConvergeDistance - Wanted).GetSafeNormal();
	const FQuat Target = FRotationMatrix::MakeFromXZ(Aim, View.GetRotation().GetUpVector()).ToQuat()
		* (HandRotation + FRotator(-55.f * ReloadDip, 0.f, 0.f)).Quaternion();

	if (bSnap)
	{
		BeamRotation = Target;
	}
	else
	{
		BeamRotation = FQuat::Slerp(BeamRotation, Target, 1.f - FMath::Exp(-FollowRate * DeltaTime)).GetNormalized();
		const float Lag = FMath::RadiansToDegrees(BeamRotation.AngularDistance(Target));
		if (Lag > MaxLagDegrees) { BeamRotation = FQuat::Slerp(Target, BeamRotation, MaxLagDegrees / Lag).GetNormalized(); }
	}
	bSnap = false;
	SetWorldLocationAndRotation(Wanted, BeamRotation);
}

void UBSFlashlightComponent::UpdateLights()
{
	float Flicker = Battery.GetFlicker();
	const UGameInstance* GameInstance = GetWorld()->GetGameInstance();
	const UBSSettingsSubsystem* Settings = GameInstance ? GameInstance->GetSubsystem<UBSSettingsSubsystem>() : nullptr;
	if (Settings && Settings->Get().bReduceFlashes) { Flicker = FMath::Lerp(1.f, Flicker, 0.3f); }
	Output = Battery.GetSteadyBrightness() * Flicker;

	const float Scale = Output * BSLogic::ExposureModel::NearWallDim(HitDistance, NearWallDistance) * ExposureScale * BSTorch::CVarIntensity.GetValueOnGameThread();
	const float Temperature = Battery.GetTemperature(FullTemperature, DyingTemperature);

	CoreLight->SetIntensity(CoreCandela * Scale);
	CoreLight->SetTemperature(Temperature);
	if (SpillLight)
	{
		SpillLight->SetIntensity(SpillCandela * Scale);
		SpillLight->SetTemperature(Temperature);
	}
	if (LensMaterial) { LensMaterial->SetScalarParameterValue(BSTorch::LensParameter, Output); }
}

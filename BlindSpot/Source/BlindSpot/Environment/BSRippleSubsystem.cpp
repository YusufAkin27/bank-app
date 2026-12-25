#include "Environment/BSRippleSubsystem.h"

#include "Audio/BSAudioSubsystem.h"
#include "BlindSpot.h"
#include "CollisionQueryParams.h"
#include "Engine/World.h"
#include "Interaction/BSWorldHelpers.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Player/BSPlayerCharacter.h"
#include "TimerManager.h"

bool UBSRippleSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UBSRippleSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	for (int32 Slot = 0; Slot < RippleSlots; ++Slot)
	{
		SetVector(FName(TEXT("Ripple"), Slot + 1), FLinearColor(0.f, 0.f, -1000.f, 0.f));
	}
	InWorld.GetTimerManager().SetTimer(PollTimer, this, &UBSRippleSubsystem::PollPlayer, 0.12f, true);
}

UMaterialParameterCollection* UBSRippleSubsystem::GetCollection()
{
	if (!bCollectionResolved)
	{
		bCollectionResolved = true;
		const TSoftObjectPtr<UMaterialParameterCollection> Asset(FSoftObjectPath(TEXT("/Game/BlindSpot/Materials/MPC_Weather.MPC_Weather")));
		Collection = Asset.LoadSynchronous();
		if (!Collection) { UE_LOG(LogBlindSpot, Warning, TEXT("MPC_Weather is missing: rain, wind and ripples do not reach the materials.")); }
	}
	return Collection;
}

void UBSRippleSubsystem::SetScalar(FName Parameter, float Value)
{
	UMaterialParameterCollection* Shared = GetCollection();
	UMaterialParameterCollectionInstance* Instance = Shared ? GetWorld()->GetParameterCollectionInstance(Shared) : nullptr;
	if (Instance) { Instance->SetScalarParameterValue(Parameter, Value); }
}

void UBSRippleSubsystem::SetVector(FName Parameter, const FLinearColor& Value)
{
	UMaterialParameterCollection* Shared = GetCollection();
	UMaterialParameterCollectionInstance* Instance = Shared ? GetWorld()->GetParameterCollectionInstance(Shared) : nullptr;
	if (Instance) { Instance->SetVectorParameterValue(Parameter, Value); }
}

void UBSRippleSubsystem::AddRipple(FVector Location, float Strength01)
{
	// FName numbers are stored plus one: slot 0 is "Ripple_0".
	const FName Parameter(TEXT("Ripple"), NextSlot + 1);
	NextSlot = (NextSlot + 1) % RippleSlots;
	SetVector(Parameter, FLinearColor(static_cast<float>(Location.X), static_cast<float>(Location.Y),
		static_cast<float>(GetWorld()->GetTimeSeconds()), FMath::Clamp(Strength01, 0.f, 1.f)));
}

void UBSRippleSubsystem::PollPlayer()
{
	const ABSPlayerCharacter* Player = BSWorld::GetPlayer(this);
	if (!Player) { return; }
	const FVector Location = Player->GetActorLocation();
	const double Moved = FVector::Dist2D(Location, LastStep);
	if (Moved < 45.0) { return; }
	LastStep = Location;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(BSPuddle), false, Player);
	Params.bReturnPhysicalMaterial = true;
	FHitResult Ground;
	if (GetWorld()->LineTraceSingleByChannel(Ground, Location, Location - FVector(0.0, 0.0, 130.0), ECC_Visibility, Params)
		&& UBSAudioSubsystem::SurfaceFromPhysMat(Ground.PhysMaterial.Get()) == EBSSurface::Water)
	{
		AddRipple(Ground.ImpactPoint, Player->IsRunning() ? 1.f : 0.5f);
	}
}

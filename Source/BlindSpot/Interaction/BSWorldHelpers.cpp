#include "Interaction/BSWorldHelpers.h"

#include "AI/BSNoiseSystem.h"
#include "Audio/BSAudioSubsystem.h"
#include "BlindSpot.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Player/BSPlayerCharacter.h"
#include "Story/BSObjectiveSubsystem.h"
#include "UI/BSSettingsSubsystem.h"
#include "UI/BSUISubsystem.h"

UAudioComponent* BSWorld::PlayCueAt(const UObject* Context, FName Cue, const FVector& Location, float Volume)
{
	UBSAudioSubsystem* Audio = Cue.IsNone() ? nullptr : GameSubsystem<UBSAudioSubsystem>(Context);
	return Audio ? Audio->PlayCueAt(Cue, Location, Volume) : nullptr;
}

UAudioComponent* BSWorld::PlayCueAttached(const UObject* Context, FName Cue, USceneComponent* Parent)
{
	UBSAudioSubsystem* Audio = Cue.IsNone() || !Parent ? nullptr : GameSubsystem<UBSAudioSubsystem>(Context);
	return Audio ? Audio->PlayCueAttached(Cue, Parent) : nullptr;
}

void BSWorld::PlayImpact(const UObject* Context, EBSSurface Surface, const FVector& Location, float Strength01)
{
	if (UBSAudioSubsystem* Audio = GameSubsystem<UBSAudioSubsystem>(Context))
	{
		Audio->PlayImpact(Surface, Location, FMath::Clamp(Strength01, 0.f, 1.f));
	}
}

void BSWorld::MakeNoise(const UObject* Context, const FVector& Location, float Loudness, EBSNoiseType Type, AActor* Source)
{
	if (Context && Loudness > 0.f)
	{
		UBSNoiseSystem::MakeNoise(Context, Location, FMath::Min(Loudness, 1.f), Type, Source);
	}
}

void BSWorld::SetStoryFlag(const UObject* Context, FName Flag, int32 Value)
{
	UBSObjectiveSubsystem* Story = Flag.IsNone() ? nullptr : GameSubsystem<UBSObjectiveSubsystem>(Context);
	if (Story) { Story->SetFlag(Flag, Value); }
}

bool BSWorld::HasStoryFlag(const UObject* Context, FName Flag)
{
	UBSObjectiveSubsystem* Story = Flag.IsNone() ? nullptr : GameSubsystem<UBSObjectiveSubsystem>(Context);
	return Story && Story->HasFlag(Flag);
}

void BSWorld::Subtitle(const UObject* Context, FName Key, float Seconds)
{
	UBSUISubsystem* UI = Key.IsNone() ? nullptr : GameSubsystem<UBSUISubsystem>(Context);
	if (UI) { UI->ShowSubtitle(Key, Seconds); }
}

bool BSWorld::ReduceFlashes(const UObject* Context)
{
	UBSSettingsSubsystem* Settings = GameSubsystem<UBSSettingsSubsystem>(Context);
	return Settings && Settings->Get().bReduceFlashes;
}

ABSPlayerCharacter* BSWorld::GetPlayer(const UObject* Context)
{
	const UWorld* World = Context ? Context->GetWorld() : nullptr;
	return World ? Cast<ABSPlayerCharacter>(UGameplayStatics::GetPlayerPawn(World, 0)) : nullptr;
}

bool BSWorld::GetPlayerView(const UObject* Context, FVector& OutLocation, FRotator& OutRotation)
{
	const UWorld* World = Context ? Context->GetWorld() : nullptr;
	const APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
	if (!Controller) { return false; }
	Controller->GetPlayerViewPoint(OutLocation, OutRotation);
	return true;
}

bool BSWorld::IsPlayerFacing(const UObject* Context, const FVector& Point, float MaxDistance, float MinDot)
{
	FVector ViewLocation;
	FRotator ViewRotation;
	if (!GetPlayerView(Context, ViewLocation, ViewRotation)) { return false; }
	const FVector Offset = Point - ViewLocation;
	const double Distance = Offset.Size();
	if (Distance > MaxDistance) { return false; }
	return Distance < 1.0 || FVector::DotProduct(Offset / Distance, ViewRotation.Vector()) >= MinDot;
}

void BSWorld::ApplyMesh(UStaticMeshComponent* Component, const TSoftObjectPtr<UStaticMesh>& Asset)
{
	if (!Component) { return; }
	UStaticMesh* Loaded = Asset.IsNull() ? nullptr : Asset.LoadSynchronous();
	if (!Loaded && !Asset.IsNull())
	{
		static TSet<FSoftObjectPath> Reported;
		bool bAlreadyReported = false;
		Reported.Add(Asset.ToSoftObjectPath(), &bAlreadyReported);
		if (!bAlreadyReported)
		{
			UE_LOG(LogBlindSpot, Warning, TEXT("Missing mesh %s (first used by %s)"), *Asset.ToString(), *GetNameSafe(Component->GetOwner()));
		}
	}
	if (Component->GetStaticMesh() != Loaded) { Component->SetStaticMesh(Loaded); }
}

void BSWorld::CollectScalarMaterials(UPrimitiveComponent* Component, FName Parameter, TArray<TObjectPtr<UMaterialInstanceDynamic>>& OutMaterials, TArray<float>& OutBaseValues)
{
	if (!Component) { return; }
	for (int32 Slot = 0; Slot < Component->GetNumMaterials(); ++Slot)
	{
		UMaterialInterface* Material = Component->GetMaterial(Slot);
		float Value = 0.f;
		if (Material && Material->GetScalarParameterValue(FHashedMaterialParameterInfo(Parameter), Value))
		{
			if (UMaterialInstanceDynamic* Dynamic = Component->CreateAndSetMaterialInstanceDynamic(Slot))
			{
				OutMaterials.Add(Dynamic);
				OutBaseValues.Add(Value);
			}
		}
	}
}

UMaterialInstanceDynamic* BSWorld::FindTextureMaterial(UPrimitiveComponent* Component, FName Parameter)
{
	if (!Component) { return nullptr; }
	for (int32 Slot = 0; Slot < Component->GetNumMaterials(); ++Slot)
	{
		UMaterialInterface* Material = Component->GetMaterial(Slot);
		UTexture* Value = nullptr;
		if (Material && Material->GetTextureParameterValue(FHashedMaterialParameterInfo(Parameter), Value))
		{
			return Component->CreateAndSetMaterialInstanceDynamic(Slot);
		}
	}
	return nullptr;
}

void BSState::SetFloat(FBSActorState& State, FName Key, float Value) { State.Values.Add(Key, FString::SanitizeFloat(Value)); }
void BSState::SetBool(FBSActorState& State, FName Key, bool bValue) { State.Values.Add(Key, bValue ? TEXT("1") : TEXT("0")); }
void BSState::SetInt(FBSActorState& State, FName Key, int32 Value) { State.Values.Add(Key, FString::FromInt(Value)); }
void BSState::SetTransform(FBSActorState& State, FName Key, const FTransform& Value) { State.Values.Add(Key, Value.ToString()); }

float BSState::GetFloat(const FBSActorState& State, FName Key, float Default)
{
	const FString* Found = State.Values.Find(Key);
	return Found ? FCString::Atof(**Found) : Default;
}

bool BSState::GetBool(const FBSActorState& State, FName Key, bool bDefault)
{
	const FString* Found = State.Values.Find(Key);
	return Found ? *Found == TEXT("1") : bDefault;
}

int32 BSState::GetInt(const FBSActorState& State, FName Key, int32 Default)
{
	const FString* Found = State.Values.Find(Key);
	return Found ? FCString::Atoi(**Found) : Default;
}

bool BSState::GetTransform(const FBSActorState& State, FName Key, FTransform& OutValue)
{
	const FString* Found = State.Values.Find(Key);
	return Found && OutValue.InitFromString(*Found);
}

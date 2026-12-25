// Single point of contact between world actors and the audio, noise, story, UI and settings modules.
#pragma once

#include "CoreMinimal.h"
#include "Core/BSTypes.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "UObject/SoftObjectPtr.h"

class ABSPlayerCharacter;
class UAudioComponent;
class UMaterialInstanceDynamic;
class UPrimitiveComponent;
class USceneComponent;
class UStaticMesh;
class UStaticMeshComponent;

namespace BSWorld
{
	/** Null outside a running game, so callers can be used from construction scripts too. */
	template <typename TSubsystem>
	TSubsystem* GameSubsystem(const UObject* Context)
	{
		const UWorld* World = Context ? Context->GetWorld() : nullptr;
		UGameInstance* GameInstance = World ? World->GetGameInstance() : nullptr;
		return GameInstance ? GameInstance->GetSubsystem<TSubsystem>() : nullptr;
	}

	template <typename TSubsystem>
	TSubsystem* WorldSubsystem(const UObject* Context)
	{
		const UWorld* World = Context ? Context->GetWorld() : nullptr;
		return World ? World->GetSubsystem<TSubsystem>() : nullptr;
	}

	UAudioComponent* PlayCueAt(const UObject* Context, FName Cue, const FVector& Location, float Volume = 1.f);
	UAudioComponent* PlayCueAttached(const UObject* Context, FName Cue, USceneComponent* Parent);
	void PlayImpact(const UObject* Context, EBSSurface Surface, const FVector& Location, float Strength01);
	void MakeNoise(const UObject* Context, const FVector& Location, float Loudness, EBSNoiseType Type, AActor* Source);

	/** None is ignored. */
	void SetStoryFlag(const UObject* Context, FName Flag, int32 Value = 1);
	bool HasStoryFlag(const UObject* Context, FName Flag);
	void Subtitle(const UObject* Context, FName Key, float Seconds = 2.5f);
	bool ReduceFlashes(const UObject* Context);

	ABSPlayerCharacter* GetPlayer(const UObject* Context);
	bool GetPlayerView(const UObject* Context, FVector& OutLocation, FRotator& OutRotation);
	/** Distance and view cone only, no occlusion. */
	bool IsPlayerFacing(const UObject* Context, const FVector& Point, float MaxDistance, float MinDot);

	/** Loads and assigns; an unresolved asset is reported once and leaves the component empty. */
	void ApplyMesh(UStaticMeshComponent* Component, const TSoftObjectPtr<UStaticMesh>& Asset);

	/** Dynamic instances of every material on Component that has the scalar parameter, with their authored values. */
	void CollectScalarMaterials(UPrimitiveComponent* Component, FName Parameter, TArray<TObjectPtr<UMaterialInstanceDynamic>>& OutMaterials, TArray<float>& OutBaseValues);
	/** Dynamic instance of the first material that has the texture parameter; null when there is none. */
	UMaterialInstanceDynamic* FindTextureMaterial(UPrimitiveComponent* Component, FName Parameter);
}

/** Typed access to the string map stored in a save file. */
namespace BSState
{
	void SetFloat(FBSActorState& State, FName Key, float Value);
	void SetBool(FBSActorState& State, FName Key, bool bValue);
	void SetInt(FBSActorState& State, FName Key, int32 Value);
	void SetTransform(FBSActorState& State, FName Key, const FTransform& Value);
	float GetFloat(const FBSActorState& State, FName Key, float Default);
	bool GetBool(const FBSActorState& State, FName Key, bool bDefault);
	int32 GetInt(const FBSActorState& State, FName Key, int32 Default);
	bool GetTransform(const FBSActorState& State, FName Key, FTransform& OutValue);
}

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "Subsystems/WorldSubsystem.h"
#include "BSLightingStateSubsystem.generated.h"

class ULightComponent;
class UMaterialInstanceDynamic;
class UWorld;

/** Row of DT_LightingStates. A row "<Map>_<State>" replaces the row "<State>" on that map. */
USTRUCT(BlueprintType)
struct FBSLightingStateRow : public FTableRowBase
{
	GENERATED_BODY()
	/** Circuits without supply. Every circuit that another state switches off and this one does not is powered. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Lighting") TArray<FName> CircuitsOff;
	/** Share of the moonlight that the clouds leave. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Lighting") float MoonShare = 1.f;
	/** Above 0: one bolt at this distance. Such a row is an event: circuits, moon and the current state stay as they are. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Lighting") float LightningMeters = 0.f;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FBSLightingStateChanged, FName, State);

/**
 * Named lighting states of the map (Normal, PowerCut, Blackout, Lightning) from DT_LightingStates.
 * Also switches what has no class of its own: placed lights and glowing static meshes with the actor tag "Circuit.<Name>".
 */
UCLASS()
class BLINDSPOT_API UBSLightingStateSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	/** False when the table has no such state. The moon takes BlendSeconds, lamps switch at once. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Lighting") bool SetLightingState(FName State, float BlendSeconds = 4.f);
	/** The last state that was set since the level was loaded; None before. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Lighting") FName GetLightingState() const { return Current; }

	UPROPERTY(BlueprintAssignable, Category = "BlindSpot|Lighting") FBSLightingStateChanged OnLightingStateChanged;

	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	struct FConsumer
	{
		FName Circuit;
		TWeakObjectPtr<AActor> Actor;
		/** Set for a light, else the materials glow. */
		TWeakObjectPtr<ULightComponent> Light;
		TArray<TWeakObjectPtr<UMaterialInstanceDynamic>> Materials;
		TArray<float> Glow;
	};

	UFUNCTION() void HandleCircuitLiveChanged(FName Circuit, bool bLive);
	UFUNCTION() void HandleVariantChanged(FName Variant, bool bActive);
	void Collect(AActor& Actor, FName Circuit);
	/** Brings one lamp in line with the supply of this moment. */
	void Apply(int32 Index);

	TArray<FConsumer> Consumers;
	FName Current;
};

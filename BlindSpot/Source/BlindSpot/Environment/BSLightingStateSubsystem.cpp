#include "Environment/BSLightingStateSubsystem.h"

#include "BlindSpot.h"
#include "Components/LightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/BSProjectSettings.h"
#include "Engine/Light.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Environment/BSPowerSubsystem.h"
#include "Environment/BSVariantSubsystem.h"
#include "Environment/BSWeatherController.h"
#include "Interaction/BSWorldHelpers.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "TimerManager.h"

bool UBSLightingStateSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UBSLightingStateSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	for (TActorIterator<AActor> It(&InWorld); It; ++It)
	{
		for (const FName& Tag : It->Tags)
		{
			FString Text = Tag.ToString();
			if (!Text.RemoveFromStart(TEXT("Circuit."))) { continue; }
			Collect(**It, FName(*Text));
			break;
		}
	}
	if (Consumers.IsEmpty()) { return; }
	if (UBSPowerSubsystem* Power = InWorld.GetSubsystem<UBSPowerSubsystem>())
	{
		Power->OnCircuitLiveChanged.AddUniqueDynamic(this, &UBSLightingStateSubsystem::HandleCircuitLiveChanged);
	}
	if (UBSVariantSubsystem* Variants = InWorld.GetSubsystem<UBSVariantSubsystem>())
	{
		Variants->OnVariantChanged.AddUniqueDynamic(this, &UBSLightingStateSubsystem::HandleVariantChanged);
	}
}

void UBSLightingStateSubsystem::Collect(AActor& Actor, FName Circuit)
{
	FConsumer Consumer;
	Consumer.Circuit = Circuit;
	Consumer.Actor = &Actor;
	if (const ALight* Light = Cast<ALight>(&Actor))
	{
		Consumer.Light = Light->GetLightComponent();
	}
	else if (const AStaticMeshActor* Prop = Cast<AStaticMeshActor>(&Actor))
	{
		TArray<TObjectPtr<UMaterialInstanceDynamic>> Materials;
		BSWorld::CollectScalarMaterials(Prop->GetStaticMeshComponent(), TEXT("EmissiveStrength"), Materials, Consumer.Glow);
		// Weak is enough: the mesh component owns them.
		for (const TObjectPtr<UMaterialInstanceDynamic>& Material : Materials) { Consumer.Materials.Add(Material.Get()); }
	}
	// The lamp classes look after themselves.
	if (Consumer.Light.IsValid() || !Consumer.Materials.IsEmpty()) { Consumers.Add(MoveTemp(Consumer)); }
}

void UBSLightingStateSubsystem::HandleCircuitLiveChanged(FName Circuit, bool bLive)
{
	const UBSPowerSubsystem* Power = GetWorldRef().GetSubsystem<UBSPowerSubsystem>();
	for (int32 Index = 0; Index < Consumers.Num(); ++Index)
	{
		const AActor* Actor = Consumers[Index].Actor.Get();
		if (Consumers[Index].Circuit != Circuit || !Actor) { continue; }
		const float Delay = !bLive && Power ? Power->GetShutdownDelay(Circuit, Actor->GetActorLocation()) : 0.f;
		if (Delay <= 0.01f)
		{
			Apply(Index);
			continue;
		}
		// Not cancelled when the power returns meanwhile: Apply looks at the supply again.
		FTimerHandle Timer;
		GetWorldRef().GetTimerManager().SetTimer(Timer, FTimerDelegate::CreateUObject(this, &UBSLightingStateSubsystem::Apply, Index), Delay, false);
	}
}

void UBSLightingStateSubsystem::HandleVariantChanged(FName Variant, bool bActive)
{
	// The variant has just shown its lights again, also those without power.
	for (int32 Index = 0; Index < Consumers.Num(); ++Index) { Apply(Index); }
}

void UBSLightingStateSubsystem::Apply(int32 Index)
{
	const FConsumer& Consumer = Consumers[Index];
	const AActor* Actor = Consumer.Actor.Get();
	const UBSPowerSubsystem* Power = GetWorldRef().GetSubsystem<UBSPowerSubsystem>();
	if (!Actor || !Power) { return; }
	const bool bLive = Power->IsCircuitLive(Consumer.Circuit);
	if (ULightComponent* Light = Consumer.Light.Get()) { Light->SetVisibility(bLive && !Actor->IsHidden()); }
	for (int32 Slot = 0; Slot < Consumer.Materials.Num(); ++Slot)
	{
		if (UMaterialInstanceDynamic* Material = Consumer.Materials[Slot].Get())
		{
			Material->SetScalarParameterValue(TEXT("EmissiveStrength"), bLive ? Consumer.Glow[Slot] : 0.f);
		}
	}
}

bool UBSLightingStateSubsystem::SetLightingState(FName State, float BlendSeconds)
{
	UWorld& World = GetWorldRef();
	const UDataTable* Table = UBSProjectSettings::Get()->LightingStateTable.LoadSynchronous();
	const TCHAR* Context = TEXT("UBSLightingStateSubsystem::SetLightingState");
	const FString Map = UWorld::RemovePIEPrefix(World.GetMapName());
	const auto Find = [Table, Context, &Map](FName Name) -> const FBSLightingStateRow*
	{
		const FBSLightingStateRow* Own = Table->FindRow<FBSLightingStateRow>(FName(*FString::Printf(TEXT("%s_%s"), *Map, *Name.ToString())), Context, false);
		return Own ? Own : Table->FindRow<FBSLightingStateRow>(Name, Context, false);
	};
	const FBSLightingStateRow* Row = Table ? Find(State) : nullptr;
	if (!Row)
	{
		UE_LOG(LogBlindSpot, Warning, TEXT("Lighting state '%s' is not in DT_LightingStates."), *State.ToString());
		return false;
	}

	ABSWeatherController* Weather = nullptr;
	for (TActorIterator<ABSWeatherController> It(&World); It && !Weather; ++It) { Weather = *It; }
	if (Row->LightningMeters > 0.f)
	{
		if (Weather) { Weather->TriggerLightning(Row->LightningMeters); }
		return Weather != nullptr;
	}

	if (UBSPowerSubsystem* Power = World.GetSubsystem<UBSPowerSubsystem>())
	{
		TSet<FName> Known;
		for (const FName& Name : Table->GetRowNames())
		{
			if (const FBSLightingStateRow* Other = Table->FindRow<FBSLightingStateRow>(Name, Context, false)) { Known.Append(Other->CircuitsOff); }
		}
		for (const FName& Circuit : Known) { Power->SetCircuitPowered(Circuit, !Row->CircuitsOff.Contains(Circuit)); }
	}
	if (Weather) { Weather->SetMoonShare(Row->MoonShare, BlendSeconds); }
	else if (Row->MoonShare < 1.f) { UE_LOG(LogBlindSpot, Warning, TEXT("%s has no BSWeatherController; the moon keeps its light in state '%s'."), *Map, *State.ToString()); }

	Current = State;
	OnLightingStateChanged.Broadcast(State);
	return true;
}

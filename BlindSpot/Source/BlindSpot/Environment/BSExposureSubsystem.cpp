#include "Environment/BSExposureSubsystem.h"

#include "BlindSpot.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/World.h"
#include "EngineUtils.h"

float UBSExposureSubsystem::DarkScale(const UObject* Context) { return BSLogic::ExposureModel::DarkScale(Find(Context)); }
float UBSExposureSubsystem::LitScale(const UObject* Context) { return BSLogic::ExposureModel::LitScale(Find(Context)); }

BSLogic::ExposureRange UBSExposureSubsystem::Find(const UObject* Context)
{
	UWorld* World = Context ? Context->GetWorld() : nullptr;
	if (!World) { return BSLogic::ExposureModel::Reference; }
	UBSExposureSubsystem* Cache = World->IsGameWorld() ? World->GetSubsystem<UBSExposureSubsystem>() : nullptr;
	// In the editor the volume may still change.
	if (!Cache) { return Read(*World); }
	if (!Cache->bRead)
	{
		Cache->Range = Read(*World);
		// Actors under construction may ask before the level is complete.
		Cache->bRead = World->AreActorsInitialized();
		if (Cache->bRead)
		{
			UE_LOG(LogBlindSpot, Log, TEXT("Exposure EV100 %.1f..%.1f: C++ lights x%.1f in the dark, x%.1f in lit rooms."), Cache->Range.Dark, Cache->Range.Lit,
				BSLogic::ExposureModel::DarkScale(Cache->Range), BSLogic::ExposureModel::LitScale(Cache->Range));
		}
	}
	return Cache->Range;
}

BSLogic::ExposureRange UBSExposureSubsystem::Read(UWorld& World)
{
	const APostProcessVolume* Best = nullptr;
	for (TActorIterator<APostProcessVolume> It(&World); It; ++It)
	{
		// The settings menu adds unbound volumes of its own; those carry no exposure range.
		const bool bUsable = It->bEnabled && It->bUnbound && It->BlendWeight > 0.f
			&& It->Settings.bOverride_AutoExposureMinBrightness && It->Settings.bOverride_AutoExposureMaxBrightness;
		if (bUsable && (!Best || It->Priority > Best->Priority)) { Best = *It; }
	}
	if (!Best) { return BSLogic::ExposureModel::Reference; }
	// EV100, because the project uses the extended luminance range (DefaultEngine.ini).
	const FPostProcessSettings& Look = Best->Settings;
	return BSLogic::ExposureModel::FromSettings(Look.AutoExposureMinBrightness, Look.AutoExposureMaxBrightness, Look.bOverride_AutoExposureBias ? Look.AutoExposureBias : 0.f);
}

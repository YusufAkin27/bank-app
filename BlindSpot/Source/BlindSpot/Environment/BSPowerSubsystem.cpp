#include "Environment/BSPowerSubsystem.h"

#include "Engine/World.h"

double UBSPowerSubsystem::Now() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetTimeSeconds() : 0.0;
}

void UBSPowerSubsystem::SetCircuitPowered(FName Circuit, bool bPowered)
{
	if (Circuit.IsNone()) { return; }
	const bool bWasLive = Model.IsLive(Circuit);
	if (!Model.SetPowered(Circuit, bPowered)) { return; }
	OnCircuitChanged.Broadcast(Circuit, bPowered);
	if (Model.IsLive(Circuit) != bWasLive) { OnCircuitLiveChanged.Broadcast(Circuit, !bWasLive); }
}

bool UBSPowerSubsystem::IsCircuitPowered(FName Circuit) const
{
	return Model.IsPowered(Circuit);
}

void UBSPowerSubsystem::BeginBlackout(FName Circuit, FVector Origin, float SecondsPerMeter)
{
	if (Circuit.IsNone()) { return; }
	const bool bWasLive = Model.IsLive(Circuit);
	if (!Model.BeginBlackout(Circuit, { Origin.X, Origin.Y, Origin.Z }, SecondsPerMeter, Now())) { return; }
	OnCircuitChanged.Broadcast(Circuit, false);
	if (bWasLive) { OnCircuitLiveChanged.Broadcast(Circuit, false); }
}

void UBSPowerSubsystem::SetCircuitSwitched(FName Circuit, bool bSwitchedOn)
{
	if (Circuit.IsNone()) { return; }
	const bool bWasLive = Model.IsLive(Circuit);
	if (Model.SetSwitched(Circuit, bSwitchedOn) && Model.IsLive(Circuit) != bWasLive)
	{
		OnCircuitLiveChanged.Broadcast(Circuit, !bWasLive);
	}
}

bool UBSPowerSubsystem::IsCircuitLive(FName Circuit) const
{
	return Model.IsLive(Circuit);
}

float UBSPowerSubsystem::GetShutdownDelay(FName Circuit, FVector Location) const
{
	return static_cast<float>(Model.ShutdownDelay(Circuit, { Location.X, Location.Y, Location.Z }, Now()));
}

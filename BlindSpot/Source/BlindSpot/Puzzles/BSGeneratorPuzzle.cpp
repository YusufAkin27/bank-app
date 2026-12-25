#include "Puzzles/BSGeneratorPuzzle.h"

#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Environment/BSPowerSubsystem.h"
#include "Interaction/BSWorldHelpers.h"
#include "Puzzles/BSPuzzleText.h"
#include "UI/BSLocalization.h"

ABSGeneratorPuzzle::ABSGeneratorPuzzle() { HintKey = TEXT("Puz_HintGenerator"); }

void ABSGeneratorPuzzle::BuildPuzzle()
{
	const FVector Small(6.0, 6.0, 6.0);
	AddPart(TEXT("Fuel"), 0, SocketOr(TEXT("Fuel"), 0, FVector(-50.0, 40.0, 70.0)), Small, FuelMesh);
	AddPart(TEXT("Choke"), 0, SocketOr(TEXT("Choke"), 0, FVector(-25.0, 40.0, 85.0)), Small, ChokeMesh);
	AddPart(TEXT("Primer"), 0, SocketOr(TEXT("Primer"), 0, FVector(0.0, 40.0, 70.0)), Small, PrimerMesh);
	AddPart(TEXT("Ignition"), 0, SocketOr(TEXT("Ignition"), 0, FVector(25.0, 40.0, 95.0)), Small, IgnitionMesh);
	AddPart(TEXT("Crank"), 0, SocketOr(TEXT("Crank"), 0, FVector(55.0, 42.0, 60.0)), FVector(12.0), CrankMesh, EBSInteractionType::Hold, 1.6f);
}

bool ABSGeneratorPuzzle::IsOn(FName PartId) const
{
	return (PartId == TEXT("Fuel") && Model.bFuel) || (PartId == TEXT("Choke") && Model.bChoke) || (PartId == TEXT("Ignition") && Model.bIgnition);
}

void ABSGeneratorPuzzle::RefreshVisuals()
{
	for (const FBSPuzzlePart& Part : Parts)
	{
		// Quarter turn about the front axis.
		if (Part.Visual) { Part.Visual->SetRelativeRotation(FQuat(FVector::YAxisVector, IsOn(Part.Id) ? UE_DOUBLE_HALF_PI : 0.0)); }
	}
}

FText ABSGeneratorPuzzle::GetPartText(const FBSPuzzlePart& Part, const APawn* InstigatorPawn) const
{
	return IsOn(Part.Id) ? BSLoc::Text(FName(*FString::Printf(TEXT("Puz_%sOff"), *Part.Id.ToString()))) : Super::GetPartText(Part, InstigatorPawn);
}

void ABSGeneratorPuzzle::OnPartUsed(const FBSPuzzlePart& Part, APawn*)
{
	if (Part.Id == TEXT("Crank"))
	{
		Crank();
		return;
	}
	if (Part.Id == TEXT("Fuel")) { Model.ToggleFuel(); }
	else if (Part.Id == TEXT("Choke")) { Model.ToggleChoke(); }
	else if (Part.Id == TEXT("Ignition")) { Model.ToggleIgnition(); }
	else
	{
		Model.Prime();
		if (!Model.bFuel) { Say(TEXT("Puz_GenDryPrimer")); }
		else if (Model.IsFlooded()) { Say(TEXT("Puz_GenFlooded")); }
	}
	PlayCue(TEXT("Handle_Rattle"), 0.1f);
	RefreshVisuals();
}

void ABSGeneratorPuzzle::Crank()
{
	using EResult = BSLogic::GeneratorModel::Result;
	const EResult Result = Model.Crank();
	PlayCue(TEXT("Car_Stop"), 0.5f);
	switch (Result)
	{
	case EResult::Running: Solve(); return;
	case EResult::NoFuel: Say(TEXT("Puz_GenNoFuel")); break;
	case EResult::NotPrimed: Say(TEXT("Puz_GenNotPrimed")); break;
	case EResult::NoIgnition: Say(TEXT("Puz_GenNoIgnition")); break;
	case EResult::Cold: Say(TEXT("Puz_GenCold")); break;
	case EResult::Flooded: Say(TEXT("Puz_GenFlooded")); break;
	case EResult::Cleared: Say(TEXT("Puz_GenCleared")); return; // Progress, not a failure.
	}
	ReportFailure();
}

void ABSGeneratorPuzzle::OnPuzzleSolved(bool bRestored)
{
	Model.bFuel = Model.bChoke = Model.bIgnition = Model.bRunning = true;
	RefreshVisuals();
	if (!EngineSound) { EngineSound = BSWorld::PlayCueAttached(this, RunningCue, Root); }
	if (bRestored) { return; } // Circuits are saved on their own.
	if (UBSPowerSubsystem* Power = BSWorld::WorldSubsystem<UBSPowerSubsystem>(this))
	{
		for (const FName& Circuit : Circuits) { Power->SetCircuitPowered(Circuit, true); }
	}
	PlayCue(TEXT("Power_Up"), 1.f);
}

FString ABSGeneratorPuzzle::SaveModel() const { return BSPuzzle::ToFString(Model.Serialize()); }
void ABSGeneratorPuzzle::LoadModel(const FString& Text) { Model.Restore(BSPuzzle::ToStd(Text)); }

#include "Puzzles/BSCircuitPuzzle.h"

#include "Components/StaticMeshComponent.h"
#include "Environment/BSPowerSubsystem.h"
#include "Interaction/BSWorldHelpers.h"
#include "Puzzles/BSPuzzleText.h"

ABSCircuitPuzzle::ABSCircuitPuzzle() { HintKey = TEXT("Puz_HintCircuit"); }

const TSoftObjectPtr<UStaticMesh>& ABSCircuitPuzzle::MeshFor(BSLogic::WireShape Shape) const
{
	switch (Shape)
	{
	case BSLogic::WireShape::Straight: return StraightMesh;
	case BSLogic::WireShape::Corner: return CornerMesh;
	case BSLogic::WireShape::Tee: return TeeMesh;
	case BSLogic::WireShape::Cross: return CrossMesh;
	default: return EndMesh;
	}
}

void ABSCircuitPuzzle::BuildPuzzle()
{
	Width = FMath::Max(1, Width);
	Model = BSLogic::CircuitModel(Width, BSPuzzle::ToVector(Tiles), Source, Sink, static_cast<std::uint32_t>(Seed));
	const int32 Rows = FMath::DivideAndRoundUp(Model.Num(), Width);
	for (int32 I = 0; I < Model.Num(); ++I)
	{
		if (Model.SolvedMaskOf(I) == 0) { continue; }
		const FVector Fallback((I % Width - (Width - 1) * 0.5) * TileSize, 4.0, ((Rows - 1) * 0.5 - I / Width) * TileSize);
		AddPart(TEXT("Tile"), I, SocketOr(TEXT("Tile"), I, Fallback), FVector(TileSize * 0.46, 2.0, TileSize * 0.46), MeshFor(BSLogic::WireShapeOf(Model.SolvedMaskOf(I)).first));
	}
	// A board whose authored solution does not connect could never be finished.
	BSLogic::CircuitModel Check = Model;
	for (int32 I = 0; I < Check.Num(); ++I) { while (Check.TurnsOf(I) != 0) { Check.Rotate(I); } }
	ensureMsgf(Check.IsSolved(), TEXT("%s: the authored tiles do not connect source and sink"), *GetName());
}

void ABSCircuitPuzzle::RefreshVisuals()
{
	const std::vector<bool> Live = Model.Powered();
	for (const FBSPuzzlePart& Part : Parts)
	{
		if (!Part.Visual) { continue; }
		const int32 Turns = BSLogic::WireShapeOf(Model.MaskOf(Part.Index)).second;
		Part.Visual->SetRelativeRotation(FQuat(FVector::YAxisVector, UE_DOUBLE_HALF_PI * Turns));
		Part.Visual->SetCustomPrimitiveDataFloat(0, Live[static_cast<std::size_t>(Part.Index)] ? 1.f : 0.f);
	}
}

void ABSCircuitPuzzle::OnPartUsed(const FBSPuzzlePart& Part, APawn*)
{
	Model.Rotate(Part.Index);
	PlayCue(TEXT("Fuse_Insert"), 0.05f);
	RefreshVisuals();
	if (Model.IsSolved()) { Solve(); }
	else if (++Moves % 16 == 0) { ReportFailure(); }
}

void ABSCircuitPuzzle::OnPuzzleSolved(bool bRestored)
{
	if (!Model.IsSolved()) { for (int32 I = 0; I < Model.Num(); ++I) { while (Model.TurnsOf(I) != 0) { Model.Rotate(I); } } }
	RefreshVisuals();
	if (bRestored) { return; }
	PlayCue(TEXT("Power_Up"), 0.4f);
	UBSPowerSubsystem* Power = Circuit.IsNone() ? nullptr : BSWorld::WorldSubsystem<UBSPowerSubsystem>(this);
	if (Power) { Power->SetCircuitPowered(Circuit, true); }
}

FString ABSCircuitPuzzle::SaveModel() const { return BSPuzzle::ToFString(Model.Serialize()); }
void ABSCircuitPuzzle::LoadModel(const FString& Text) { Model.Restore(BSPuzzle::ToStd(Text)); }

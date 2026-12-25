#include "Puzzles/BSValvePuzzle.h"

#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "Environment/BSWaterVolume.h"
#include "Puzzles/BSPuzzleText.h"
#include "UI/BSLocalization.h"

ABSValvePuzzle::ABSValvePuzzle()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false; // Only while a wheel turns or the water falls.
	ValveKeys = { TEXT("Valve_Feed"), TEXT("Valve_Return"), TEXT("Valve_Drain") };
	HintKey = TEXT("Puz_HintValves");
}

void ABSValvePuzzle::BuildPuzzle()
{
	if (Order.IsEmpty()) { Order.Add(0); }
	Model = BSLogic::ValveModel(BSPuzzle::ToVector(Order), TurnsToOpen);
	for (int32 I = 0; I < Model.Num(); ++I)
	{
		const FVector Offset = SocketOr(TEXT("Valve"), I, FVector((I - (Model.Num() - 1) * 0.5) * ValveSpacing, 18.0, 110.0));
		AddPart(TEXT("Valve"), I, Offset, FVector(WheelRadius, 6.0, WheelRadius), WheelMesh, EBSInteractionType::Drag);
	}
	if (!Water)
	{
		double Nearest = FMath::Square(3000.0);
		for (TActorIterator<ABSWaterVolume> It(GetWorld()); It; ++It)
		{
			const double Distance = FVector::DistSquared(It->GetActorLocation(), GetActorLocation());
			if (Distance < Nearest)
			{
				Nearest = Distance;
				Water = *It;
			}
		}
	}
	FloodedDepthCm = Water ? Water->DepthCm : 0.f;
}

float ABSValvePuzzle::WantedDepth() const { return FMath::Lerp(FloodedDepthCm, FMath::Min(DrainedDepthCm, FloodedDepthCm), Model.Drained01()); }

void ABSValvePuzzle::SetWaterDepth(float DepthCm)
{
	if (!Water || FMath::IsNearlyEqual(Water->DepthCm, DepthCm, 0.01f)) { return; }
	// The volume has no runtime setter; this is the function that lays out its box and surface from DepthCm.
	Water->DepthCm = DepthCm;
	Water->OnConstruction(Water->GetActorTransform());
}

void ABSValvePuzzle::RefreshVisuals()
{
	for (const FBSPuzzlePart& Part : Parts)
	{
		if (Part.Visual) { Part.Visual->SetRelativeRotation(FQuat(FVector::YAxisVector, -UE_DOUBLE_TWO_PI * Model.WheelTurns(Part.Index))); } // Opens anticlockwise.
	}
}

FText ABSValvePuzzle::GetPartText(const FBSPuzzlePart& Part, const APawn*) const
{
	const FText Name = ValveKeys.IsValidIndex(Part.Index) ? BSLoc::Text(ValveKeys[Part.Index]) : FText::AsNumber(Part.Index + 1);
	return BSLoc::Format(Model.IsOpen(Part.Index) ? TEXT("Puz_ValveOpen") : TEXT("Puz_ValveTurn"), { Name });
}

void ABSValvePuzzle::OnPartUsed(const FBSPuzzlePart& Part, APawn*)
{
	HeldValve = Part.Index;
	bBindReported = false;
	SetActorTickEnabled(true);
}

void ABSValvePuzzle::OnPartDragged(const FBSPuzzlePart& Part, FVector2D LookDelta, float DeltaTime)
{
	if (Model.IsOpen(Part.Index)) { return; }
	// The length of the hand's path counts, so circles and strokes both work.
	const float Revolutions = FMath::Min(static_cast<float>(LookDelta.Size()) / FMath::Max(1.f, LookPerTurn), 0.9f * DeltaTime);
	if (Revolutions <= 0.f) { return; }

	if (Model.IsBinding(Part.Index))
	{
		if (!bBindReported)
		{
			bBindReported = true;
			PlayCue(TEXT("Handle_Rattle"), 0.3f);
			Say(TEXT("Puz_ValveStuck"));
			ReportFailure();
		}
		return;
	}
	const bool bOpened = Model.Turn(Part.Index, Revolutions);
	CreakIn -= Revolutions;
	if (CreakIn <= 0.f)
	{
		CreakIn = 0.6f;
		PlayCue(TEXT("Amb_MetalSway"), 0.25f);
	}
	RefreshVisuals();
	if (bOpened)
	{
		PlayCue(TEXT("Amb_PipeGroan"), 0.5f);
		if (Model.IsSolved()) { Solve(); }
	}
}

void ABSValvePuzzle::OnPartReleased(const FBSPuzzlePart&) { HeldValve = INDEX_NONE; }

void ABSValvePuzzle::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const bool bSettling = Model.Settle(DeltaSeconds, HeldValve);
	RefreshVisuals();
	const float Wanted = WantedDepth();
	if (Water) { SetWaterDepth(FMath::FInterpConstantTo(Water->DepthCm, Wanted, DeltaSeconds, DrainCmPerSecond)); }
	const bool bFalling = Water && !FMath::IsNearlyEqual(Water->DepthCm, Wanted, 0.02f);
	if (HeldValve == INDEX_NONE && !bSettling && !bFalling) { SetActorTickEnabled(false); }
}

void ABSValvePuzzle::OnPuzzleSolved(bool)
{
	// Solved from outside: open what is still shut, in order.
	for (int32 Step = 0; Step < Model.Num(); ++Step)
	{
		for (int32 Valve = 0; Valve < Model.Num(); ++Valve) { if (Model.IsNext(Valve)) { Model.Turn(Valve, TurnsToOpen * 2.f); break; } }
	}
	RefreshVisuals();
	SetActorTickEnabled(true); // The water still has to run off.
}

FString ABSValvePuzzle::SaveModel() const { return BSPuzzle::ToFString(Model.Serialize()); }
void ABSValvePuzzle::LoadModel(const FString& Text)
{
	Model.Restore(BSPuzzle::ToStd(Text));
	SetWaterDepth(WantedDepth());
}

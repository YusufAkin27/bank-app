#include "Puzzles/BSRadioTuningPuzzle.h"

#include "Audio/BSAudioSubsystem.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Interaction/BSWorldHelpers.h"
#include "Puzzles/BSPuzzleText.h"

ABSRadioTuningPuzzle::ABSRadioTuningPuzzle()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false; // Runs from the first touch until the radio falls silent.
	HintKey = TEXT("Puz_HintRadio");
}

void ABSRadioTuningPuzzle::BuildPuzzle()
{
	Model.Target = TargetKhz;
	Model.Tolerance = ToleranceKhz;
	AddPart(TEXT("Dial"), 0, SocketOr(TEXT("Dial"), 0, FVector(12.0, 9.0, 8.0)), FVector(5.0, 4.0, 5.0), DialMesh, EBSInteractionType::Drag);
	Screen = AddScreen(ScreenCentre, FVector2D(16.0, 4.0), FIntPoint(480, 120));
}

void ABSRadioTuningPuzzle::EndPlay(const EEndPlayReason::Type Reason)
{
	SwitchOff(0.f);
	Super::EndPlay(Reason);
}

void ABSRadioTuningPuzzle::SwitchOff(float FadeSeconds)
{
	UBSAudioSubsystem* Audio = Static ? BSWorld::GameSubsystem<UBSAudioSubsystem>(this) : nullptr;
	if (Audio) { Audio->StopComponent(Static, FadeSeconds); }
	Static = nullptr;
	SetActorTickEnabled(false);
}

void ABSRadioTuningPuzzle::RefreshVisuals()
{
	const float Turn01 = (Model.Frequency - Model.Min) / (Model.Max - Model.Min);
	if (const FBSPuzzlePart* Dial = FindPart(TEXT("Dial")); Dial && Dial->Visual)
	{
		Dial->Visual->SetRelativeRotation(FQuat(FVector::YAxisVector, FMath::DegreesToRadians(Turn01 * 1080.0))); // Three turns over the band.
	}
	FLinearColor Lamp = FLinearColor(1.f, 0.62f, 0.22f) * (0.25f + 0.75f * Model.Signal()); // Brightens near the station.
	Lamp.A = 1.f;
	SetScreenText(Screen, FText::FromString(FString::Printf(TEXT("%d kHz"), FMath::RoundToInt32(Model.Frequency))), Lamp, 52.f);
}

void ABSRadioTuningPuzzle::OnPartUsed(const FBSPuzzlePart&, APawn*)
{
	bHeld = true;
	Idle = 0.f;
	if (!Static) { Static = BSWorld::PlayCueAttached(this, TEXT("Radio_Static"), Root); }
	SetActorTickEnabled(true);
}

void ABSRadioTuningPuzzle::OnPartDragged(const FBSPuzzlePart&, FVector2D LookDelta, float)
{
	// Fine steps while the hand moves slowly, whole bands when it sweeps.
	const float Move = static_cast<float>(LookDelta.X);
	if (FMath::IsNearlyZero(Move)) { return; }
	Model.Tune(Move * (1.f + FMath::Min(FMath::Abs(Move), 10.f)));
	RefreshVisuals();
}

void ABSRadioTuningPuzzle::OnPartReleased(const FBSPuzzlePart&)
{
	bHeld = false;
	if (!Model.OnStation()) { ReportFailure(); }
}

void ABSRadioTuningPuzzle::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Static) { Static->SetVolumeMultiplier(FMath::Lerp(1.f, 0.12f, Model.Signal())); }
	if (Model.Advance(DeltaSeconds))
	{
		Solve();
		return;
	}
	Idle = bHeld || Model.OnStation() ? 0.f : Idle + DeltaSeconds;
	if (Idle > 6.f) { SwitchOff(1.5f); }
}

void ABSRadioTuningPuzzle::OnPuzzleSolved(bool bRestored)
{
	Model.bSolved = true;
	SwitchOff(0.8f);
	if (bRestored) { return; }
	PlayCue(MessageCue, 0.25f);
	Say(MessageKey, 8.f);
}

FString ABSRadioTuningPuzzle::SaveModel() const { return BSPuzzle::ToFString(Model.Serialize()); }
void ABSRadioTuningPuzzle::LoadModel(const FString& Text) { Model.Restore(BSPuzzle::ToStd(Text)); }

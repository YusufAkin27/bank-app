#pragma once

#include "Core/Logic/PuzzleModels.h"
#include "CoreMinimal.h"
#include "Puzzles/BSPuzzleBase.h"
#include "BSRadioTuningPuzzle.generated.h"

class UAudioComponent;

/** Medium wave radio: drag the dial until the noise thins out and hold the station. Optional socket Dial_0. */
UCLASS()
class BLINDSPOT_API ABSRadioTuningPuzzle : public ABSPuzzleBase
{
	GENERATED_BODY()

public:
	ABSRadioTuningPuzzle();

	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle", meta = (ClampMin = "520", ClampMax = "1610")) float TargetKhz = 1071.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle", meta = (ClampMin = "1")) float ToleranceKhz = 4.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TSoftObjectPtr<UStaticMesh> DialMesh;
	/** Heard on the station, and its caption. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FName MessageCue = TEXT("Vo_CallName");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FName MessageKey = TEXT("Puz_RadioMessage");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FVector ScreenCentre = FVector(0.0, 9.0, 14.0);

protected:
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void BuildPuzzle() override;
	virtual void RefreshVisuals() override;
	virtual void OnPartUsed(const FBSPuzzlePart& Part, APawn* InstigatorPawn) override;
	virtual void OnPartDragged(const FBSPuzzlePart& Part, FVector2D LookDelta, float DeltaTime) override;
	virtual void OnPartReleased(const FBSPuzzlePart& Part) override;
	virtual FString SaveModel() const override;
	virtual void LoadModel(const FString& Text) override;
	virtual void OnPuzzleSolved(bool bRestored) override;

private:
	void SwitchOff(float FadeSeconds);

	BSLogic::RadioModel Model;
	UPROPERTY(Transient) TObjectPtr<UWidgetComponent> Screen;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Static;
	bool bHeld = false;
	/** Seconds since the hand left the dial off station. */
	float Idle = 0.f;
};

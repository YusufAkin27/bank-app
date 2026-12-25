#pragma once

#include "CoreMinimal.h"
#include "Core/BSInterfaces.h"
#include "GameFramework/Actor.h"
#include "BSPuzzleBase.generated.h"

class UBoxComponent;
class USceneComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UWidgetComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FBSOnPuzzleSolved, FName, PuzzleId);

/** One thing on a puzzle that can be aimed at: a lever, a dial, a tile. */
USTRUCT()
struct FBSPuzzlePart
{
	GENERATED_BODY()
	UPROPERTY(Transient) TObjectPtr<UBoxComponent> Box;
	/** Null when the part is drawn by the body mesh. */
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Visual;
	FName Id;
	int32 Index = 0;
	EBSInteractionType Type = EBSInteractionType::Press;
	float HoldSeconds = 0.f;
};

/**
 * Base of every in-world puzzle: aimed parts, prompts, hints, solved state and saving.
 * Bodies follow the project's mesh convention: the front is +Y, so seen from the front +X is right and +Z is up.
 */
UCLASS(Abstract)
class BLINDSPOT_API ABSPuzzleBase : public AActor, public IInteractable, public IBSSaveable
{
	GENERATED_BODY()

public:
	ABSPuzzleBase();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FName PuzzleId;
	/** Save id; PuzzleId when empty. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FName PersistentId;
	/** Body: panel, cabinet, table. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TSoftObjectPtr<UStaticMesh> Mesh;
	/** Story flag set when solved. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FName SetFlag;
	/** Story flag needed before the puzzle reacts. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FName RequiredFlag;
	/** Thought shown after HintAfterFailures wrong attempts; points at the clue in the environment. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FName HintKey;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle", meta = (ClampMin = "1")) int32 HintAfterFailures = 2;

	UFUNCTION(BlueprintPure, Category = "Puzzle") bool IsSolved() const { return bSolved; }
	UFUNCTION(BlueprintCallable, Category = "Puzzle") void Solve();
	UPROPERTY(BlueprintAssignable, Category = "Puzzle") FBSOnPuzzleSolved OnSolved;

	// IInteractable
	virtual bool CanInteract_Implementation(APawn* InstigatorPawn) const override;
	virtual FText GetInteractionText_Implementation(APawn* InstigatorPawn) const override;
	virtual EBSInteractionType GetInteractionType_Implementation() const override;
	virtual float GetHoldDuration_Implementation() const override;
	virtual void BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit) override;
	virtual void DragInteract_Implementation(APawn* InstigatorPawn, FVector2D LookDelta, float DeltaTime) override;
	virtual void EndInteract_Implementation(APawn* InstigatorPawn) override;
	virtual void SetFocused_Implementation(bool bFocused) override {}
	virtual bool GetHandTarget_Implementation(FTransform& OutTransform) const override;

	// IBSSaveable
	virtual FName GetSaveId_Implementation() const override;
	virtual void CaptureState_Implementation(FBSActorState& OutState) const override;
	virtual void RestoreState_Implementation(const FBSActorState& State) override;

protected:
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;

	// For subclasses.
	/** Creates parts and the model. Runs once, before any state is restored. */
	virtual void BuildPuzzle() {}
	/** Moves visuals to match the model. */
	virtual void RefreshVisuals() {}
	virtual void OnPartUsed(const FBSPuzzlePart& Part, APawn* InstigatorPawn) {}
	virtual void OnPartDragged(const FBSPuzzlePart& Part, FVector2D LookDelta, float DeltaTime) {}
	virtual void OnPartReleased(const FBSPuzzlePart& Part) {}
	virtual FText GetPartText(const FBSPuzzlePart& Part, const APawn* InstigatorPawn) const;
	/** Parts keep reacting after the solution (a power switch, for example). */
	virtual bool IsUsableWhenSolved() const { return false; }
	virtual FString SaveModel() const { return FString(); }
	virtual void LoadModel(const FString& Text) {}
	/** Extra effects of the solution; bRestored is true when a save brings it back. */
	virtual void OnPuzzleSolved(bool bRestored) {}

	/** Local offset and half extent in cm. VisualMesh may be null. The returned reference dies with the next AddPart. */
	FBSPuzzlePart& AddPart(FName Id, int32 Index, const FVector& Offset, const FVector& HalfExtent, const TSoftObjectPtr<UStaticMesh>& VisualMesh = nullptr, EBSInteractionType Type = EBSInteractionType::Press, float HoldSeconds = 0.f);
	/** Offset of socket "<Prefix>_<Index>" on the body mesh, or Fallback. */
	FVector SocketOr(const TCHAR* Prefix, int32 Index, const FVector& Fallback) const;
	/** Faces the front of the body. */
	UWidgetComponent* AddScreen(const FVector& Offset, FVector2D SizeCm, FIntPoint Pixels, bool bTransparent = false);
	void SetScreenText(UWidgetComponent* Screen, const FText& Text, const FLinearColor& Color, float FontSize = 22.f, bool bMirrored = false) const;
	/** Loudness above 0 is heard by the creature. */
	void PlayCue(FName Cue, float Loudness = 0.f) const;
	void Say(FName SubtitleKey, float Seconds = 3.f) const;
	void ReportFailure();
	const FBSPuzzlePart* FindPart(FName Id, int32 Index = 0) const;
	/** The part in use, else the one under the crosshair. */
	const FBSPuzzlePart* GetAimedPart() const;

	UPROPERTY(VisibleAnywhere, Category = "Puzzle") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, Category = "Puzzle") TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY(Transient) TArray<FBSPuzzlePart> Parts;

private:
	void EnsureBuilt();
	int32 TraceAimedPart() const;

	bool bBuilt = false;
	bool bSolved = false;
	int32 Failures = 0;
	/** Part being dragged or held; keeps it while the aim wanders. */
	int32 ActivePart = INDEX_NONE;
};

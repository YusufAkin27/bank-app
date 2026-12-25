#pragma once

#include "Core/Logic/PuzzleModels.h"
#include "CoreMinimal.h"
#include "Puzzles/BSPuzzleBase.h"
#include "BSGeneratorPuzzle.generated.h"

class UAudioComponent;

/**
 * Diesel generator: fuel valve, choke, primer, ignition, crank. Every failed start names what the engine lacks.
 * Optional sockets: Fuel_0, Choke_0, Primer_0, Ignition_0, Crank_0.
 */
UCLASS()
class BLINDSPOT_API ABSGeneratorPuzzle : public ABSPuzzleBase
{
	GENERATED_BODY()

public:
	ABSGeneratorPuzzle();

	/** Circuits powered by the running engine. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TArray<FName> Circuits;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TSoftObjectPtr<UStaticMesh> FuelMesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TSoftObjectPtr<UStaticMesh> ChokeMesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TSoftObjectPtr<UStaticMesh> PrimerMesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TSoftObjectPtr<UStaticMesh> IgnitionMesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") TSoftObjectPtr<UStaticMesh> CrankMesh;
	/** Looping cue of the running engine. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FName RunningCue = TEXT("Car_Engine");

protected:
	virtual void BuildPuzzle() override;
	virtual void RefreshVisuals() override;
	virtual void OnPartUsed(const FBSPuzzlePart& Part, APawn* InstigatorPawn) override;
	virtual FText GetPartText(const FBSPuzzlePart& Part, const APawn* InstigatorPawn) const override;
	virtual FString SaveModel() const override;
	virtual void LoadModel(const FString& Text) override;
	virtual void OnPuzzleSolved(bool bRestored) override;

private:
	void Crank();
	/** Switch-like parts only. */
	bool IsOn(FName PartId) const;

	BSLogic::GeneratorModel Model;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> EngineSound;
};

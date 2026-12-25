#pragma once

#include "CoreMinimal.h"
#include "Puzzles/BSWordEntryPuzzle.h"
#include "BSMirrorTextPuzzle.generated.h"

/** Letter lock whose word is written on a wall in mirror writing; only a mirror makes it readable at a glance. */
UCLASS()
class BLINDSPOT_API ABSMirrorTextPuzzle : public ABSWordEntryPuzzle
{
	GENERATED_BODY()

public:
	ABSMirrorTextPuzzle();

	/** Writing in the actor's frame, its front along +Y; place it where a BSMirrorActor shows it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle", meta = (MakeEditWidget)) FTransform WritingTransform = FTransform(FRotator(0.0, 180.0, 0.0), FVector(0.0, 300.0, 40.0));
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FVector2D WritingSizeCm = FVector2D(90.0, 26.0);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Puzzle") FLinearColor WritingColor = FLinearColor(0.16f, 0.02f, 0.015f);

protected:
	virtual void BuildPuzzle() override;
};

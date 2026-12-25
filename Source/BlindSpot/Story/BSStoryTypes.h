// Data and flag names of the story module.
#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "BSStoryTypes.generated.h"

/** Row of DT_Objectives. The row name (Obj_*) is also the string key of the objective text. */
USTRUCT(BlueprintType)
struct FBSObjectiveRow : public FTableRowBase
{
	GENERATED_BODY()
	/** Thought of the player when he takes long; None = no hint. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Objective") FName HintKey;
	/** Seconds until the hint; it comes back after twice that time. 0 = never. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Objective") float HintSeconds = 0.f;
	/** Story progress 0..1 while this objective is active. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Objective") float Progress = 0.f;
	/** False = followed silently, nothing on the screen (chase). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Objective") bool bAnnounce = true;
};

/** Flags used only inside the story module and its layouts. */
namespace BSStoryFlags
{
	// Demo, set by triggers and pickups of the layouts.
	inline const FName PathStarted(TEXT("Demo.PathStarted"));
	inline const FName PathSteps(TEXT("Demo.PathSteps"));
	inline const FName PathFigure(TEXT("Demo.PathFigure"));
	inline const FName UsedSideEntrance(TEXT("Demo.UsedSideEntrance"));
	inline const FName LobbyIn(TEXT("Demo.LobbyIn"));
	// Demo, set by the director.
	inline const FName PathStepsDone(TEXT("Demo.PathStepsDone"));
	inline const FName SecurityReached(TEXT("Demo.SecurityReached"));
	inline const FName HasFuse(TEXT("Demo.HasFuse"));

	// Facts for the endings of the full game.
	inline const FName FinaleReached(TEXT("Story.FinaleReached"));
	/** 1 = leave, 2 = expose, 3 = stay with Elif. */
	inline const FName FinalChoice(TEXT("Story.FinalChoice"));
	inline const FName TapesSolved(TEXT("Story.TapesSolved"));
	inline const FName FacedWitness(TEXT("Story.FacedWitness"));
	inline const FName NamesRestored(TEXT("Story.NamesRestored"));
	inline const FName Deaths(TEXT("Story.Deaths"));
}

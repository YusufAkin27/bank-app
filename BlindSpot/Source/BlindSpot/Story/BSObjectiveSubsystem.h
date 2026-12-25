// Story state of the running game: flags, objective, documents read, ending.
#pragma once

#include "CoreMinimal.h"
#include "Core/BSTypes.h"
#include "Story/BSStoryTypes.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "BSObjectiveSubsystem.generated.h"

class UBSSaveGame;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FBSFlagChanged, FName, Flag, int32, Value);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FBSObjectiveChanged, FName, ObjectiveId);

UCLASS()
class BLINDSPOT_API UBSObjectiveSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()
public:
	UPROPERTY(BlueprintAssignable, Category = "BlindSpot|Story") FBSFlagChanged OnFlagChanged;
	/** None = no objective. */
	UPROPERTY(BlueprintAssignable, Category = "BlindSpot|Story") FBSObjectiveChanged OnObjectiveChanged;

	/** The previous objective counts as completed. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Story") void SetObjective(FName ObjectiveId);
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Story") void CompleteObjective(FName ObjectiveId);
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Story") FName GetCurrentObjective() const { return CurrentObjective; }
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Story") bool IsObjectiveCompleted(FName ObjectiveId) const { return Completed.Contains(ObjectiveId); }
	/** Null for an unknown id. */
	static const FBSObjectiveRow* FindRow(FName ObjectiveId);

	/** Value 0 clears the flag. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Story") void SetFlag(FName Flag, int32 Value = 1);
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Story") int32 GetFlag(FName Flag) const;
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Story") bool HasFlag(FName Flag) const { return GetFlag(Flag) != 0; }

	/** The first reading of a document costs stability (DT_Documents, RealityCost). */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Story") void MarkDocumentRead(FName DocumentId);
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Story") bool HasReadDocument(FName DocumentId) const { return Documents.Contains(DocumentId); }
	const TArray<FName>& GetReadDocuments() const { return Documents; }

	/** 0..1, never falls. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Story") float GetStoryProgress() const { return Progress; }
	/** The ending for the facts so far; None before the last choice. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Story") EBSEnding EvaluateEnding() const;

	UFUNCTION(BlueprintCallable, Category = "BlindSpot|Story") void ResetAll();
	void CaptureTo(UBSSaveGame* Save) const;
	void RestoreFrom(const UBSSaveGame* Save);

private:
	void RefreshProgress();

	TMap<FName, int32> Flags;
	FName CurrentObjective;
	TArray<FName> Completed;
	/** In the order of reading. */
	TArray<FName> Documents;
	float Progress = 0.f;
};

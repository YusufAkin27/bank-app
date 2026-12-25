#include "Story/BSObjectiveSubsystem.h"

#include "Core/BSProjectSettings.h"
#include "Core/Logic/EndingResolver.h"
#include "Engine/DataTable.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Horror/BSRealityComponent.h"
#include "Horror/BSSceneIndex.h"
#include "Player/BSPlayerCharacter.h"
#include "Save/BSSaveGame.h"
#include "UI/BSUISubsystem.h"

DEFINE_LOG_CATEGORY_STATIC(LogBSStory, Log, All);

namespace
{
	const UDataTable* TableOf(const TSoftObjectPtr<UDataTable>& Soft, const UScriptStruct* RowStruct)
	{
		const UDataTable* Table = Soft.LoadSynchronous();
		return Table && Table->GetRowStruct() == RowStruct ? Table : nullptr;
	}
}

const FBSObjectiveRow* UBSObjectiveSubsystem::FindRow(FName ObjectiveId)
{
	const UDataTable* Table = ObjectiveId.IsNone() ? nullptr : TableOf(UBSProjectSettings::Get()->ObjectiveTable, FBSObjectiveRow::StaticStruct());
	return Table ? Table->FindRow<FBSObjectiveRow>(ObjectiveId, TEXT("BSObjective"), false) : nullptr;
}

void UBSObjectiveSubsystem::SetObjective(FName ObjectiveId)
{
	if (CurrentObjective == ObjectiveId)
	{
		return;
	}
	if (!CurrentObjective.IsNone())
	{
		Completed.AddUnique(CurrentObjective);
	}
	CurrentObjective = ObjectiveId;
	RefreshProgress();
	const FBSObjectiveRow* Row = FindRow(ObjectiveId);
	if (!ObjectiveId.IsNone() && (!Row || Row->bAnnounce))
	{
		if (UBSUISubsystem* UI = GetGameInstance()->GetSubsystem<UBSUISubsystem>())
		{
			UI->ShowObjective(ObjectiveId);
		}
	}
	UE_LOG(LogBSStory, Log, TEXT("Objective: %s"), *ObjectiveId.ToString());
	OnObjectiveChanged.Broadcast(CurrentObjective);
}

void UBSObjectiveSubsystem::CompleteObjective(FName ObjectiveId)
{
	if (ObjectiveId.IsNone())
	{
		return;
	}
	Completed.AddUnique(ObjectiveId);
	if (CurrentObjective == ObjectiveId)
	{
		CurrentObjective = NAME_None;
		OnObjectiveChanged.Broadcast(NAME_None);
	}
}

void UBSObjectiveSubsystem::RefreshProgress()
{
	if (const FBSObjectiveRow* Row = FindRow(CurrentObjective))
	{
		Progress = FMath::Max(Progress, FMath::Clamp(Row->Progress, 0.f, 1.f));
	}
}

void UBSObjectiveSubsystem::SetFlag(FName Flag, int32 Value)
{
	if (Flag.IsNone() || GetFlag(Flag) == Value)
	{
		return;
	}
	if (Value == 0)
	{
		Flags.Remove(Flag);
	}
	else
	{
		Flags.Add(Flag, Value);
	}
	UE_LOG(LogBSStory, Verbose, TEXT("Flag %s = %d"), *Flag.ToString(), Value);
	OnFlagChanged.Broadcast(Flag, Value);
}

int32 UBSObjectiveSubsystem::GetFlag(FName Flag) const
{
	const int32* Value = Flags.Find(Flag);
	return Value ? *Value : 0;
}

void UBSObjectiveSubsystem::MarkDocumentRead(FName DocumentId)
{
	if (DocumentId.IsNone() || Documents.Contains(DocumentId))
	{
		return;
	}
	Documents.Add(DocumentId);
	const UDataTable* Table = TableOf(UBSProjectSettings::Get()->DocumentTable, FBSDocumentRow::StaticStruct());
	const FBSDocumentRow* Row = Table ? Table->FindRow<FBSDocumentRow>(DocumentId, TEXT("BSDocument"), false) : nullptr;
	const ABSPlayerCharacter* Player = UBSSceneIndex::GetPlayer(GetGameInstance()->GetWorld());
	if (Row && Row->RealityCost > 0.f && Player && Player->GetReality())
	{
		Player->GetReality()->ApplyLoss(Row->RealityCost, DocumentId);
	}
}

EBSEnding UBSObjectiveSubsystem::EvaluateEnding() const
{
	BSLogic::EndingInputs In;
	In.bReachedFinale = HasFlag(BSStoryFlags::FinaleReached);
	In.Choice = static_cast<BSLogic::EFinalChoice>(FMath::Clamp(GetFlag(BSStoryFlags::FinalChoice), 0, 3));
	if (const UDataTable* Table = TableOf(UBSProjectSettings::Get()->DocumentTable, FBSDocumentRow::StaticStruct()))
	{
		Table->ForeachRow<FBSDocumentRow>(TEXT("BSEnding"), [this, &In](const FName& Id, const FBSDocumentRow& Row)
		{
			if (Row.bKeyDocument)
			{
				++In.KeyDocumentsTotal;
				In.KeyDocumentsRead += Documents.Contains(Id) ? 1 : 0;
			}
		});
	}
	In.bFoundElifFile = HasReadDocument(TEXT("Doc_ElifFile"));
	In.bTapesSolved = HasFlag(BSStoryFlags::TapesSolved);
	In.bFacedWitness = HasFlag(BSStoryFlags::FacedWitness);
	In.bRestoredNames = HasFlag(BSStoryFlags::NamesRestored);
	In.Deaths = GetFlag(BSStoryFlags::Deaths);
	const ABSPlayerCharacter* Player = UBSSceneIndex::GetPlayer(GetGameInstance()->GetWorld());
	In.RealityStability = Player && Player->GetReality() ? Player->GetReality()->GetStability() : 100.f;
	return static_cast<EBSEnding>(static_cast<uint8>(BSLogic::EndingResolver::Resolve(In)));
}

void UBSObjectiveSubsystem::ResetAll()
{
	Flags.Reset();
	Completed.Reset();
	Documents.Reset();
	Progress = 0.f;
	CurrentObjective = NAME_None;
	OnObjectiveChanged.Broadcast(NAME_None);
}

void UBSObjectiveSubsystem::CaptureTo(UBSSaveGame* Save) const
{
	if (Save)
	{
		Save->StoryFlags = Flags;
		Save->CurrentObjective = CurrentObjective;
		Save->CompletedObjectives = Completed;
		Save->ReadDocuments = Documents;
	}
}

void UBSObjectiveSubsystem::RestoreFrom(const UBSSaveGame* Save)
{
	if (!Save)
	{
		return;
	}
	Flags = Save->StoryFlags;
	Completed = Save->CompletedObjectives;
	Documents = Save->ReadDocuments;
	CurrentObjective = Save->CurrentObjective;
	Progress = 0.f;
	for (const FName& Id : Completed)
	{
		if (const FBSObjectiveRow* Row = FindRow(Id))
		{
			Progress = FMath::Max(Progress, Row->Progress);
		}
	}
	RefreshProgress();
	// No flag broadcasts: the actors restore their own state, the directors read the flags on their next update.
	OnObjectiveChanged.Broadcast(CurrentObjective);
}

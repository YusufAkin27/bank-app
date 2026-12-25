#pragma once

#include "CoreMinimal.h"
#include "Core/BSTypes.h"
#include "Core/Logic/SaveVersioning.h"
#include "Engine/TimerHandle.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "BSSaveSubsystem.generated.h"

class ABSPlayerCharacter;
class UBSProfileSave;
class UBSSaveGame;
class UTexture2D;

/** One line of the save slot screen. */
USTRUCT(BlueprintType)
struct FBSSlotInfo
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly, Category = "Save") int32 Slot = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Save") bool bExists = false;
	/** A file is there but neither it nor its backup can be read. */
	UPROPERTY(BlueprintReadOnly, Category = "Save") bool bDamaged = false;
	UPROPERTY(BlueprintReadOnly, Category = "Save") FDateTime SavedAt;
	UPROPERTY(BlueprintReadOnly, Category = "Save") float PlaySeconds = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Save") int32 Chapter = 1;
	UPROPERTY(BlueprintReadOnly, Category = "Save") FName Checkpoint;
	UPROPERTY(BlueprintReadOnly, Category = "Save") TObjectPtr<UTexture2D> Thumbnail;
};

struct FBSChapterDef
{
	int32 Number;
	FName TitleKey;
	FName Map;
	FName StartTag;
	bool bInDemo;
};

DECLARE_MULTICAST_DELEGATE_OneParam(FBSOnSaved, int32 /*Slot*/);

/**
 * Slots 0 (automatic) to 3. File = 16 byte header (magic, version, size, CRC) + serialized UBSSaveGame.
 * The previous good file is kept as "<slot>_bak" and used when the main file is damaged.
 */
UCLASS()
class BLINDSPOT_API UBSSaveSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	static constexpr int32 AutoSlot = 0;
	static constexpr int32 NumSlots = 4;

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	/** Manual slots are refused outside safe zones; see CanSaveManually. */
	bool SaveToSlot(int32 Slot, FName Checkpoint);
	/** Reads the slot and travels to its map; ApplyPendingLoadToWorld finishes the job there. */
	bool LoadSlot(int32 Slot);
	void AutoSave(FName Checkpoint);
	bool HasAnySave() const;
	int32 GetLatestSlot() const;
	TArray<FBSSlotInfo> ListSlots();
	void DeleteSlot(int32 Slot);
	/** Call once per map after all actors have begun play and the player is possessed. Safe without a pending load. */
	void ApplyPendingLoadToWorld(UWorld* World);
	float GetPlaySeconds() const;

	/** Fills OutReasonKey with a string key when false. */
	bool CanSaveManually(FName& OutReasonKey) const;
	FName GetLastCheckpoint() const { return LastCheckpoint; }

	/** Fresh state for a new game or a chapter start. Does not travel. */
	void BeginNewGame(int32 Chapter = 1);
	bool HasPendingLoad() const { return Pending != nullptr; }

	static TConstArrayView<FBSChapterDef> GetChapters();
	bool IsChapterUnlocked(int32 Chapter) const;
	bool StartChapter(int32 Chapter);
	static int32 ChapterForMap(FName Map);

	const UBSProfileSave* GetProfile() const { return Profile; }
	void RecordDocument(FName DocId);
	void RecordEnding(EBSEnding Ending);
	void RecordDemoCompleted();

	FBSOnSaved OnSaved;

private:
	static FString SlotName(int32 Slot, const TCHAR* Suffix = TEXT(""));
	static BSLogic::SaveVerdict ReadFile(const FString& Name, TArray<uint8>& OutBytes);
	UBSSaveGame* ReadSlot(int32 Slot, bool& bOutDamaged) const;
	bool WriteSlot(int32 Slot, UBSSaveGame* Data) const;
	static bool Migrate(UBSSaveGame* Data, uint32 FromVersion);

	/** Keeps the state of a map that is being left, so that it is unchanged on return. */
	void HandlePreLoadMap(const FString& MapName);
	UBSSaveGame* Capture(FName Checkpoint);
	void CapturePlayer(UBSSaveGame* Data) const;
	void CaptureWorld(UBSSaveGame* Data, UWorld* World) const;
	void RestoreWorld(const UBSSaveGame* Data, UWorld* World) const;
	void RestorePlayer(const UBSSaveGame* Data, UWorld* World);
	void BeginGrace(UWorld* World, float Seconds);
	void EndGrace();
	bool IsBeingHunted(UWorld* World) const;
	bool IsInSafeZone(const ABSPlayerCharacter* Player, FName& OutCheckpoint) const;
	ABSPlayerCharacter* FindPlayer() const;

	void RequestThumbnail(int32 Slot);
	void HandleScreenshot(int32 Width, int32 Height, const TArray<FColor>& Pixels);
	UTexture2D* LoadThumbnail(int32 Slot) const;

	void LoadProfile();
	void SaveProfile() const;

	/** Accumulated state of the running game: maps already left, history. */
	UPROPERTY(Transient) TObjectPtr<UBSSaveGame> Session;
	/** Waits for the next map. */
	UPROPERTY(Transient) TObjectPtr<UBSSaveGame> Pending;
	UPROPERTY(Transient) TObjectPtr<UBSProfileSave> Profile;

	FName LastCheckpoint;
	float PlaySecondsBase = 0.f;
	double PlayStartedAt = 0.0;
	int32 ThumbnailSlot = INDEX_NONE;
	FDelegateHandle ScreenshotHandle;
	FDelegateHandle PreLoadHandle;
	FTimerHandle GraceTimer;
};

// Pages opened from inside the game: bag, item inspection, documents, journal, map.
#pragma once

#include "CoreMinimal.h"
#include "UI/BSMenuPage.h"
#include "BSGamePages.generated.h"

class ABSInspectStage;
class ABSPlayerCharacter;
class SBSMapDrawing;
class UBSTargetImage;
class UVerticalBox;

/** Marks pages that may replace each other with their own keys. */
UCLASS(Abstract)
class UBSGamePage : public UBSMenuPage
{
	GENERATED_BODY()

protected:
	ABSPlayerCharacter* GetPlayer() const;
	/** "Kapat" on the first page, "Geri" above another one. */
	void AddCloseEntry(UPanelWidget* Parent);
};

/** Shares the 3D stage between the bag and the inspection. */
UCLASS(Abstract)
class UBSStagePage : public UBSGamePage
{
	GENERATED_BODY()

protected:
	void ShowItem(FName ItemId);
	UBSTargetImage* AddStageImage(UCanvasPanel* Canvas, FIntPoint Resolution, const FAnchors& Anchors);
	virtual void NativeTick(const FGeometry& Geometry, float DeltaTime) override;
	virtual void NativeDestruct() override;

	UPROPERTY(Transient) TObjectPtr<ABSInspectStage> Stage;
};

UCLASS()
class UBSInventoryPage : public UBSStagePage
{
	GENERATED_BODY()

public:
	virtual void HandleBack() override;

protected:
	virtual void BuildPage(UCanvasPanel* Canvas) override;
	virtual FLinearColor GetBackdrop() const override { return FLinearColor(0.014f, 0.013f, 0.010f, 0.97f); }

private:
	void BuildItems(UVerticalBox* List);
	void BuildActions(UVerticalBox* List);
	void Highlight(FName ItemId);
	void UseSelected();

	UPROPERTY(Transient) TObjectPtr<UTextBlock> ItemName;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> Description;
	/** Set while the actions of one item are shown. */
	FName Selected;
	int32 ItemFocus = 0;
	FName Message;
};

UCLASS()
class UBSInspectPage : public UBSStagePage
{
	GENERATED_BODY()

public:
	void SetItem(FName InItemId) { ItemId = InItemId; }

protected:
	virtual void BuildPage(UCanvasPanel* Canvas) override;
	virtual FLinearColor GetBackdrop() const override { return FLinearColor::Black; }
	virtual void NativeTick(const FGeometry& Geometry, float DeltaTime) override;
	virtual FReply NativeOnPreviewKeyDown(const FGeometry& Geometry, const FKeyEvent& Event) override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply NativeOnMouseButtonUp(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply NativeOnMouseMove(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply NativeOnMouseWheel(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply NativeOnAnalogValueChanged(const FGeometry& Geometry, const FAnalogInputEvent& Event) override;

private:
	UPROPERTY(Transient) TObjectPtr<UTextBlock> SideText;
	FName ItemId;
	FName ShownKey;
	FVector2D Stick = FVector2D::ZeroVector;
	float ZoomRate = 0.f;
	bool bTurning = false;
};

/** One sheet on the dark table. See Localization: line prefixes choose centred, handwritten, stamped or ruled lines. */
UCLASS()
class UBSDocumentPage : public UBSGamePage
{
	GENERATED_BODY()

public:
	void SetDocument(FName InDocId) { DocId = InDocId; }
	static FText GetTitle(FName InDocId);

protected:
	virtual void BuildPage(UCanvasPanel* Canvas) override;
	virtual void NativeTick(const FGeometry& Geometry, float DeltaTime) override;
	virtual FLinearColor GetBackdrop() const override { return FLinearColor(0.f, 0.f, 0.f, 0.9f); }
	virtual FReply NativeOnPreviewKeyDown(const FGeometry& Geometry, const FKeyEvent& Event) override;
	virtual FReply NativeOnAnalogValueChanged(const FGeometry& Geometry, const FAnalogInputEvent& Event) override;

private:
	void AddLine(UVerticalBox* Sheet, FString Line);

	UPROPERTY(Transient) TObjectPtr<UScrollBox> Scroll;
	FName DocId;
	float ScrollRate = 0.f;
};

UCLASS()
class UBSJournalPage : public UBSGamePage
{
	GENERATED_BODY()

protected:
	virtual void BuildPage(UCanvasPanel* Canvas) override;
	virtual FLinearColor GetBackdrop() const override { return FLinearColor(0.f, 0.f, 0.f, 0.92f); }

private:
	void ShowNote(FName TitleKey, FName NoteKey);

	UPROPERTY(Transient) TObjectPtr<UTextBlock> NoteTitle;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> NoteText;
};

struct FBSMapRoom
{
	FBox2f Box = FBox2f(ForceInit);
	FText Label;
	bool bVisited = false;
	bool bHere = false;
};

struct FBSMapDoor
{
	FVector2f At = FVector2f::ZeroVector;
	bool bLocked = false;
};

/** Pencil drawing of the rooms, made from the level's own area volumes: it is always to scale. */
UCLASS()
class UBSMapDrawing : public UWidget
{
	GENERATED_BODY()

public:
	void SetContent(TArray<FBSMapRoom> InRooms, TArray<FBSMapDoor> InDoors);
	virtual void ReleaseSlateResources(bool bReleaseChildren) override;

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;

private:
	TArray<FBSMapRoom> Rooms;
	TArray<FBSMapDoor> Doors;
	TSharedPtr<SBSMapDrawing> Drawing;
};

UCLASS()
class UBSMapPage : public UBSGamePage
{
	GENERATED_BODY()

protected:
	virtual void BuildPage(UCanvasPanel* Canvas) override;
	virtual FLinearColor GetBackdrop() const override { return FLinearColor(0.f, 0.f, 0.f, 0.92f); }

private:
	bool Collect(TArray<FBSMapRoom>& OutRooms, TArray<FBSMapDoor>& OutDoors) const;
};

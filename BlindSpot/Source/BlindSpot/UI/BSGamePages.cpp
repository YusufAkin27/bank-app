#include "UI/BSGamePages.h"

#include "Audio/BSAudioSubsystem.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Image.h"
#include "Components/ScrollBox.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Core/BSProjectSettings.h"
#include "Core/BSTypes.h"
#include "Engine/DataTable.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Environment/BSAreaVolume.h"
#include "Environment/BSVariantSubsystem.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Horror/BSRealityComponent.h"
#include "Interaction/BSDoorActor.h"
#include "Inventory/BSInventoryComponent.h"
#include "Player/BSFlashlightComponent.h"
#include "Player/BSPlayerCharacter.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateRenderer.h"
#include "Save/BSSaveSubsystem.h"
#include "Story/BSObjectiveSubsystem.h"
#include "UI/BSInspectStage.h"
#include "UI/BSLocalization.h"
#include "UI/BSUISubsystem.h"
#include "Widgets/SLeafWidget.h"

namespace
{
	const FVector2D PageTopLeft = FVector2D::ZeroVector;
	const FVector2D PageMiddle(0.5, 0.5);
	const FLinearColor PenBlue(0.020f, 0.035f, 0.110f, 1.f);
	const FLinearColor StampRed(0.36f, 0.035f, 0.030f, 0.85f);

	const FBSDocumentRow* FindDocument(FName DocId)
	{
		const UDataTable* Table = UBSProjectSettings::Get()->DocumentTable.LoadSynchronous();
		return Table ? Table->FindRow<FBSDocumentRow>(DocId, TEXT("UBSDocumentPage"), false) : nullptr;
	}

	/** Sheet with a soft shadow and a second, slightly turned sheet below it. */
	void AddPaper(UWidgetTree* Tree, UCanvasPanel* Canvas, const FVector2D& Position, const FVector2D& Size, float Angle)
	{
		UImage* Shadow = BSUI::Texture(Tree, nullptr, FLinearColor(0.f, 0.f, 0.f, 0.55f));
		Shadow->SetRenderTransformAngle(Angle);
		BSUI::Place(Canvas, Shadow, PageMiddle, PageMiddle, Position + FVector2D(14.0, 18.0), Size);
		UImage* Under = BSUI::Texture(Tree, BSUI::PaperTexture(), FLinearColor(0.30f, 0.29f, 0.27f));
		Under->SetRenderTransformAngle(Angle + 1.7f);
		BSUI::Place(Canvas, Under, PageMiddle, PageMiddle, Position + FVector2D(5.0, 4.0), Size);
		UImage* Sheet = BSUI::Texture(Tree, BSUI::PaperTexture(), FLinearColor(0.86f, 0.84f, 0.80f));
		Sheet->SetRenderTransformAngle(Angle);
		BSUI::Place(Canvas, Sheet, PageMiddle, PageMiddle, Position, Size);
	}
}

// ---- Shared ---------------------------------------------------------------------------------------------------

ABSPlayerCharacter* UBSGamePage::GetPlayer() const { return Cast<ABSPlayerCharacter>(GetOwningPlayerPawn()); }

void UBSGamePage::AddCloseEntry(UPanelWidget* Parent)
{
	AddEntry(Parent, BSLoc::Text(TEXT("Common_Close")), 17.f, [this]() { HandleBack(); });
}

UBSTargetImage* UBSStagePage::AddStageImage(UCanvasPanel* Canvas, FIntPoint Resolution, const FAnchors& Anchors)
{
	if (!Stage) { Stage = ABSInspectStage::Spawn(GetWorld(), Resolution); }
	UBSTargetImage* Image = WidgetTree->ConstructWidget<UBSTargetImage>();
	Image->SetTarget(Stage ? Stage->GetTarget() : nullptr);
	Image->SetVisibility(ESlateVisibility::HitTestInvisible);
	UCanvasPanelSlot* ImageSlot = Canvas->AddChildToCanvas(Image);
	ImageSlot->SetAnchors(Anchors);
	ImageSlot->SetOffsets(FMargin(0.f));
	return Image;
}

void UBSStagePage::ShowItem(FName ItemId)
{
	const FBSItemRow* Row = UBSInventoryComponent::FindItem(ItemId);
	if (Stage) { Stage->SetItem(Row ? Row->Mesh : TSoftObjectPtr<UStaticMesh>()); }
}

void UBSStagePage::NativeTick(const FGeometry& Geometry, float DeltaTime)
{
	Super::NativeTick(Geometry, DeltaTime);
	if (Stage) { Stage->Advance(DeltaTime); }
}

void UBSStagePage::NativeDestruct()
{
	if (IsValid(Stage)) { Stage->Destroy(); }
	Stage = nullptr;
	Super::NativeDestruct();
}

// ---- Bag ------------------------------------------------------------------------------------------------------

void UBSInventoryPage::BuildPage(UCanvasPanel* Canvas)
{
	// Khaki canvas on the left like an opened messenger bag: weave, a seam and its stitches.
	AddStageImage(Canvas, FIntPoint(960, 1080), FAnchors(0.42f, 0.f, 1.f, 1.f));
	UImage* Weave = BSUI::Texture(WidgetTree, BSUI::CanvasTexture(), BSUI::Khaki * 0.42f);
	FSlateBrush Brush = Weave->GetBrush();
	Brush.Tiling = ESlateBrushTileType::Both;
	Weave->SetBrush(Brush);
	UCanvasPanelSlot* WeaveSlot = Canvas->AddChildToCanvas(Weave);
	WeaveSlot->SetAnchors(FAnchors(0.f, 0.f, 0.42f, 1.f));
	WeaveSlot->SetOffsets(FMargin(0.f));
	UCanvasPanelSlot* ShadeSlot = Canvas->AddChildToCanvas(BSUI::Texture(WidgetTree, BSUI::VignetteTexture(), FLinearColor(0.f, 0.f, 0.f, 0.9f)));
	ShadeSlot->SetAnchors(FAnchors(0.f, 0.f, 0.42f, 1.f));
	ShadeSlot->SetOffsets(FMargin(0.f));
	for (int32 I = 0; I < 46; ++I)
	{
		UBorder* Stitch = BSUI::Fill(WidgetTree, FLinearColor(0.42f, 0.38f, 0.26f, 0.55f));
		Stitch->SetVisibility(ESlateVisibility::HitTestInvisible);
		BSUI::Place(Canvas, Stitch, FVector2D(0.42, I / 46.0), FVector2D(1.0, 0.0), FVector2D(-22.0, 6.0), FVector2D(1.5, 12.0));
	}

	AddHeader(Canvas, TEXT("Inventory_Title"));
	UVerticalBox* List = WidgetTree->ConstructWidget<UVerticalBox>();
	BSUI::Place(Canvas, List, PageTopLeft, PageTopLeft, FVector2D(120.0, 190.0), FVector2D(520.0, 780.0));

	ItemName = BSUI::Text(WidgetTree, FText::GetEmpty(), EBSFont::Light, 25.f, BSUI::Cream, 80);
	BSUI::Place(Canvas, ItemName, FVector2D(0.47, 1.0), FVector2D(0.0, 1.0), FVector2D(0.0, -190.0));
	Description = BSUI::Text(WidgetTree, FText::GetEmpty(), EBSFont::Light, 16.f, BSUI::Dim, 10);
	Description->SetWrapTextAt(780.f);
	BSUI::Place(Canvas, Description, FVector2D(0.47, 1.0), FVector2D::ZeroVector, FVector2D(0.0, -176.0));

	if (Selected.IsNone()) { BuildItems(List); }
	else { BuildActions(List); }
}

void UBSInventoryPage::BuildItems(UVerticalBox* List)
{
	const ABSPlayerCharacter* Player = GetPlayer();
	const TArray<FBSInventoryEntry> Items = Player ? Player->GetInventory()->GetEntries() : TArray<FBSInventoryEntry>();
	if (Items.IsEmpty()) { List->AddChildToVerticalBox(BSUI::Text(WidgetTree, BSLoc::Text(TEXT("Inventory_Empty")), EBSFont::Light, 18.f, BSUI::Dim)); }
	for (const FBSInventoryEntry& Item : Items)
	{
		const FBSItemRow* Row = UBSInventoryComponent::FindItem(Item.ItemId);
		FText Name = Row ? BSLoc::Text(Row->NameKey) : FText::FromName(Item.ItemId);
		if (Item.Count > 1) { Name = BSLoc::Format(TEXT("Inventory_Count"), { Name, FText::AsNumber(Item.Count) }); }
		UBSMenuEntry* Entry = AddEntry(List, Name, 20.f, [this, Id = Item.ItemId]()
		{
			ItemFocus = FocusIndex;
			FocusIndex = 0;
			Selected = Id;
			Message = NAME_None;
			RequestRebuild();
		});
		Entry->OnHighlighted = [this, Id = Item.ItemId]() { Highlight(Id); };
	}
	AddCloseEntry(List);
}

void UBSInventoryPage::BuildActions(UVerticalBox* List)
{
	const FBSItemRow* Row = UBSInventoryComponent::FindItem(Selected);
	const EBSItemCategory Category = Row ? Row->Category : EBSItemCategory::Tool;
	const bool bJournal = Selected == TEXT("Journal");
	Highlight(Selected);

	FName UseKey;
	if (Category == EBSItemCategory::Battery) { UseKey = TEXT("Action_LoadBattery"); }
	else if (Category == EBSItemCategory::Medicine) { UseKey = TEXT("Action_TakePill"); }
	else if (Category == EBSItemCategory::MapPiece) { UseKey = TEXT("Action_OpenMap"); }
	else if (bJournal) { UseKey = TEXT("Action_OpenJournal"); }
	if (!UseKey.IsNone()) { AddEntry(List, BSLoc::Text(UseKey), 20.f, [this]() { UseSelected(); }); }
	AddEntry(List, BSLoc::Text(TEXT("Action_Inspect")), 20.f, [this]() { if (UBSUISubsystem* UI = GetUI()) { UI->OpenInspect(Selected); } });
	AddBackEntry(List);
	if (!Message.IsNone())
	{
		UTextBlock* Line = BSUI::Text(WidgetTree, BSLoc::Text(Message), EBSFont::Light, 15.f, BSUI::Amber, 30);
		Line->SetWrapTextAt(480.f);
		List->AddChildToVerticalBox(Line)->SetPadding(FMargin(0.f, 18.f, 0.f, 0.f));
	}
}

void UBSInventoryPage::Highlight(FName ItemId)
{
	const FBSItemRow* Row = UBSInventoryComponent::FindItem(ItemId);
	ItemName->SetText(Row ? BSLoc::Text(Row->NameKey) : FText::FromName(ItemId));
	Description->SetText(Row ? BSLoc::Text(Row->DescriptionKey) : FText::GetEmpty());
	ShowItem(ItemId);
}

void UBSInventoryPage::UseSelected()
{
	ABSPlayerCharacter* Player = GetPlayer();
	UBSUISubsystem* UI = GetUI();
	const FBSItemRow* Row = UBSInventoryComponent::FindItem(Selected);
	if (!Player || !UI || !Row) { return; }

	if (Selected == TEXT("Journal")) { UI->ToggleJournal(); return; }
	if (Row->Category == EBSItemCategory::MapPiece) { UI->ToggleMap(); return; }
	if (Row->Category == EBSItemCategory::Battery)
	{
		Message = Player->GetFlashlight()->ReloadBattery() ? TEXT("Msg_BatteryLoaded") : TEXT("Msg_BatteryNotNeeded");
	}
	else if (Row->Category == EBSItemCategory::Medicine)
	{
		if (Player->GetReality()->GetStability() >= 99.f) { Message = TEXT("Msg_PillNotNeeded"); }
		else if (Player->GetInventory()->RemoveItem(Selected))
		{
			Player->GetReality()->Recover(22.f, TEXT("Pills"));
			Message = TEXT("Msg_PillTaken");
		}
	}
	if (!Player->GetInventory()->HasItem(Selected))
	{
		Selected = NAME_None;
		FocusIndex = 0;
	}
	RequestRebuild();
}

void UBSInventoryPage::HandleBack()
{
	if (Selected.IsNone())
	{
		Super::HandleBack();
		return;
	}
	Selected = NAME_None;
	Message = NAME_None;
	FocusIndex = ItemFocus;
	RequestRebuild();
}

// ---- Inspection -----------------------------------------------------------------------------------------------

void UBSInspectPage::BuildPage(UCanvasPanel* Canvas)
{
	const bool bFirst = Stage == nullptr;
	AddStageImage(Canvas, FIntPoint(1920, 1080), FAnchors(0.f, 0.f, 1.f, 1.f));
	if (bFirst) { ShowItem(ItemId); }

	const FBSItemRow* Row = UBSInventoryComponent::FindItem(ItemId);
	UTextBlock* Name = BSUI::Text(WidgetTree, Row ? BSLoc::Text(Row->NameKey) : FText::FromName(ItemId), EBSFont::Light, 25.f, BSUI::Cream, 80);
	BSUI::Place(Canvas, Name, PageTopLeft, PageTopLeft, FVector2D(120.0, 84.0));

	SideText = BSUI::Text(WidgetTree, FText::GetEmpty(), EBSFont::Handwriting, 21.f, BSUI::Cream, 10);
	SideText->SetJustification(ETextJustify::Center);
	SideText->SetWrapTextAt(860.f);
	BSUI::AddShadow(SideText);
	BSUI::Place(Canvas, SideText, FVector2D(0.5, 1.0), FVector2D(0.5, 1.0), FVector2D(0.0, -130.0));
	ShownKey = NAME_None;

	BSUI::Place(Canvas, BSUI::Text(WidgetTree, BSLoc::Text(TEXT("Inspect_Help")), EBSFont::Light, 13.f, BSUI::Dim, 60), FVector2D(1.0, 1.0), FVector2D(1.0, 1.0), FVector2D(-90.0, -60.0));
	UVerticalBox* List = WidgetTree->ConstructWidget<UVerticalBox>();
	BSUI::Place(Canvas, List, FVector2D(0.0, 1.0), FVector2D(0.0, 1.0), FVector2D(120.0, -50.0), FVector2D(260.0, 76.0));
	AddEntry(List, BSLoc::Text(TEXT("Inspect_Flip")), 17.f, [this]() { if (Stage) { Stage->Flip(); } });
	AddCloseEntry(List);
}

void UBSInspectPage::NativeTick(const FGeometry& Geometry, float DeltaTime)
{
	Super::NativeTick(Geometry, DeltaTime);
	if (!Stage || !SideText) { return; }
	const float Step = FMath::Min(DeltaTime, 0.05f);
	if (!Stick.IsNearlyZero(0.15)) { Stage->Turn(static_cast<float>(Stick.X) * 150.f * Step, static_cast<float>(Stick.Y) * 150.f * Step); }
	if (FMath::Abs(ZoomRate) > 0.1f) { Stage->Zoom(ZoomRate * 9.f * Step); }

	const FBSItemRow* Row = UBSInventoryComponent::FindItem(ItemId);
	const FName Key = Row ? (Stage->IsShowingBack() ? Row->BackTextKey : Row->FrontTextKey) : NAME_None;
	if (Key != ShownKey)
	{
		ShownKey = Key;
		SideText->SetText(BSLoc::Text(Key));
	}
}

FReply UBSInspectPage::NativeOnPreviewKeyDown(const FGeometry& Geometry, const FKeyEvent& Event)
{
	const FKey Key = Event.GetKey();
	if (Stage)
	{
		// Left and right are free here: the two entries only use up and down.
		if (Key == EKeys::Left || Key == EKeys::Gamepad_DPad_Left) { Stage->Turn(-15.f, 0.f); return FReply::Handled(); }
		if (Key == EKeys::Right || Key == EKeys::Gamepad_DPad_Right) { Stage->Turn(15.f, 0.f); return FReply::Handled(); }
		if (Key == EKeys::PageUp) { Stage->Zoom(1.f); return FReply::Handled(); }
		if (Key == EKeys::PageDown) { Stage->Zoom(-1.f); return FReply::Handled(); }
	}
	return Super::NativeOnPreviewKeyDown(Geometry, Event);
}

FReply UBSInspectPage::NativeOnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event)
{
	Super::NativeOnMouseButtonDown(Geometry, Event);
	bTurning = true;
	return FReply::Handled().CaptureMouse(TakeWidget());
}

FReply UBSInspectPage::NativeOnMouseButtonUp(const FGeometry&, const FPointerEvent&)
{
	bTurning = false;
	return FReply::Handled().ReleaseMouseCapture();
}

FReply UBSInspectPage::NativeOnMouseMove(const FGeometry&, const FPointerEvent& Event)
{
	if (!bTurning || !Stage) { return FReply::Unhandled(); }
	const FVector2D Delta(Event.GetCursorDelta());
	Stage->Turn(static_cast<float>(Delta.X) * 0.45f, static_cast<float>(-Delta.Y) * 0.45f);
	return FReply::Handled();
}

FReply UBSInspectPage::NativeOnMouseWheel(const FGeometry&, const FPointerEvent& Event)
{
	if (Stage) { Stage->Zoom(Event.GetWheelDelta()); }
	return FReply::Handled();
}

FReply UBSInspectPage::NativeOnAnalogValueChanged(const FGeometry& Geometry, const FAnalogInputEvent& Event)
{
	const FKey Key = Event.GetKey();
	const float Value = Event.GetAnalogValue();
	if (Key == EKeys::Gamepad_RightX) { Stick.X = Value; return FReply::Handled(); }
	if (Key == EKeys::Gamepad_RightY) { Stick.Y = Value; return FReply::Handled(); }
	if (Key == EKeys::Gamepad_RightTriggerAxis) { ZoomRate = Value; return FReply::Handled(); }
	if (Key == EKeys::Gamepad_LeftTriggerAxis) { ZoomRate = -Value; return FReply::Handled(); }
	return Super::NativeOnAnalogValueChanged(Geometry, Event);
}

// ---- Documents ------------------------------------------------------------------------------------------------

FText UBSDocumentPage::GetTitle(FName InDocId)
{
	const FBSDocumentRow* Row = FindDocument(InDocId);
	return BSLoc::Text(Row ? Row->TitleKey : InDocId);
}

void UBSDocumentPage::BuildPage(UCanvasPanel* Canvas)
{
	const FVector2D Size(690.0, 975.0);
	AddPaper(WidgetTree, Canvas, FVector2D::ZeroVector, Size, -0.6f);

	Scroll = WidgetTree->ConstructWidget<UScrollBox>();
	Scroll->SetScrollBarVisibility(ESlateVisibility::Collapsed);
	Scroll->SetConsumeMouseWheel(EConsumeMouseWheel::Always);
	Scroll->SetRenderTransformAngle(-0.6f);
	BSUI::Place(Canvas, Scroll, PageMiddle, PageMiddle, FVector2D(0.0, 0.0), Size - FVector2D(130.0, 110.0));
	UVerticalBox* Sheet = WidgetTree->ConstructWidget<UVerticalBox>();
	Scroll->AddChild(Sheet);

	const FBSDocumentRow* Row = FindDocument(DocId);
	TArray<FString> Lines;
	BSLoc::Text(Row ? Row->BodyKey : DocId).ToString().ParseIntoArray(Lines, TEXT("\n"), false);
	for (FString& Line : Lines) { AddLine(Sheet, MoveTemp(Line)); }

	UVerticalBox* List = WidgetTree->ConstructWidget<UVerticalBox>();
	BSUI::Place(Canvas, List, FVector2D(0.0, 1.0), FVector2D(0.0, 1.0), FVector2D(120.0, -60.0), FVector2D(220.0, 40.0));
	AddCloseEntry(List);
	BSUI::Place(Canvas, BSUI::Text(WidgetTree, BSLoc::Text(TEXT("Document_Help")), EBSFont::Light, 13.f, BSUI::Dim, 60), FVector2D(1.0, 1.0), FVector2D(1.0, 1.0), FVector2D(-90.0, -60.0));

	if (UBSSaveSubsystem* Saves = Sub<UBSSaveSubsystem>()) { Saves->RecordDocument(DocId); }
}

/**
 * Prefixes:  "# " centred heading   "= " centred line   "~ " handwriting (blue pen)   "! " red stamp
 *            "> " right aligned     "---" ruled line    anything else: typewriter
 */
void UBSDocumentPage::AddLine(UVerticalBox* Sheet, FString Line)
{
	if (Line.TrimStartAndEnd() == TEXT("---"))
	{
		USizeBox* Rule = WidgetTree->ConstructWidget<USizeBox>();
		Rule->SetHeightOverride(1.f);
		Rule->SetContent(BSUI::Fill(WidgetTree, BSUI::Ink * FLinearColor(1.f, 1.f, 1.f, 0.55f)));
		Sheet->AddChildToVerticalBox(Rule)->SetPadding(FMargin(0.f, 9.f));
		return;
	}

	const TCHAR Prefix = Line.Len() >= 2 && Line[1] == TEXT(' ') ? Line[0] : TEXT('\0');
	EBSFont Face = EBSFont::Typewriter;
	float Size = 13.f;
	FLinearColor Color = BSUI::Ink;
	ETextJustify::Type Justify = ETextJustify::Left;
	float Angle = 0.f;
	int32 Spacing = 0;
	switch (Prefix)
	{
	case TEXT('#'): Size = 15.f; Justify = ETextJustify::Center; Spacing = 60; break;
	case TEXT('='): Justify = ETextJustify::Center; break;
	case TEXT('>'): Justify = ETextJustify::Right; break;
	case TEXT('~'): Face = EBSFont::Handwriting; Size = 17.f; Color = PenBlue; break;
	case TEXT('!'): Face = EBSFont::Regular; Size = 17.f; Color = StampRed; Justify = ETextJustify::Right; Angle = -3.5f; Spacing = 140; break;
	default: break;
	}
	const bool bPrefixed = Prefix == TEXT('#') || Prefix == TEXT('=') || Prefix == TEXT('>') || Prefix == TEXT('~') || Prefix == TEXT('!');
	if (bPrefixed) { Line.RightChopInline(2); }

	UTextBlock* Block = BSUI::Text(WidgetTree, FText::FromString(Line.IsEmpty() ? FString(TEXT(" ")) : Line), Face, Size, Color, Spacing);
	Block->SetAutoWrapText(true);
	Block->SetJustification(Justify);
	Block->SetRenderTransformAngle(Angle);
	Block->SetLineHeightPercentage(1.12f);
	Sheet->AddChildToVerticalBox(Block);
}

void UBSDocumentPage::NativeTick(const FGeometry& Geometry, float DeltaTime)
{
	Super::NativeTick(Geometry, DeltaTime);
	if (Scroll && FMath::Abs(ScrollRate) > 0.15f)
	{
		Scroll->SetScrollOffset(FMath::Clamp(Scroll->GetScrollOffset() - ScrollRate * 900.f * FMath::Min(DeltaTime, 0.05f), 0.f, Scroll->GetScrollOffsetOfEnd()));
	}
}

FReply UBSDocumentPage::NativeOnPreviewKeyDown(const FGeometry& Geometry, const FKeyEvent& Event)
{
	const FKey Key = Event.GetKey();
	float Step = 0.f;
	if (Key == EKeys::Down || Key == EKeys::Gamepad_DPad_Down) { Step = 70.f; }
	else if (Key == EKeys::Up || Key == EKeys::Gamepad_DPad_Up) { Step = -70.f; }
	else if (Key == EKeys::PageDown) { Step = 600.f; }
	else if (Key == EKeys::PageUp) { Step = -600.f; }
	if (Step != 0.f && Scroll)
	{
		Scroll->SetScrollOffset(FMath::Clamp(Scroll->GetScrollOffset() + Step, 0.f, Scroll->GetScrollOffsetOfEnd()));
		return FReply::Handled();
	}
	return Super::NativeOnPreviewKeyDown(Geometry, Event);
}

FReply UBSDocumentPage::NativeOnAnalogValueChanged(const FGeometry& Geometry, const FAnalogInputEvent& Event)
{
	if (Event.GetKey() == EKeys::Gamepad_RightY)
	{
		ScrollRate = Event.GetAnalogValue();
		return FReply::Handled();
	}
	return Super::NativeOnAnalogValueChanged(Geometry, Event);
}

// ---- Journal --------------------------------------------------------------------------------------------------

void UBSJournalPage::BuildPage(UCanvasPanel* Canvas)
{
	AddHeader(Canvas, TEXT("Journal_Title"));
	AddPaper(WidgetTree, Canvas, FVector2D(330.0, 10.0), FVector2D(640.0, 860.0), 0.8f);
	NoteTitle = BSUI::Text(WidgetTree, FText::GetEmpty(), EBSFont::Typewriter, 14.f, BSUI::Ink);
	NoteTitle->SetWrapTextAt(500.f);
	NoteTitle->SetRenderTransformAngle(0.8f);
	BSUI::Place(Canvas, NoteTitle, PageMiddle, FVector2D::ZeroVector, FVector2D(80.0, -340.0));
	NoteText = BSUI::Text(WidgetTree, FText::GetEmpty(), EBSFont::Handwriting, 20.f, PenBlue);
	NoteText->SetWrapTextAt(500.f);
	NoteText->SetLineHeightPercentage(1.35f);
	NoteText->SetRenderTransformAngle(0.8f);
	BSUI::Place(Canvas, NoteText, PageMiddle, FVector2D::ZeroVector, FVector2D(80.0, -270.0));

	UScrollBox* List = WidgetTree->ConstructWidget<UScrollBox>();
	List->SetScrollBarVisibility(ESlateVisibility::Collapsed);
	UCanvasPanelSlot* ListSlot = Canvas->AddChildToCanvas(List);
	ListSlot->SetAnchors(FAnchors(0.f, 0.f, 0.f, 1.f));
	ListSlot->SetOffsets(FMargin(120.f, 186.f, 640.f, 80.f));

	const auto Section = [this, List](FName Key) { List->AddChild(BSUI::Text(WidgetTree, BSLoc::Upper(Key), EBSFont::Light, 14.f, BSUI::Dim, 260)); };
	const UBSObjectiveSubsystem* Story = Sub<UBSObjectiveSubsystem>();
	UBSUISubsystem* UI = GetUI();
	if (!Story) { return; }

	Section(TEXT("Journal_Objective"));
	const FName Current = Story->GetCurrentObjective();
	const FName NoteKey(*(TEXT("Note_") + Current.ToString()));
	UBSMenuEntry* Goal = AddEntry(List, Current.IsNone() ? BSLoc::Text(TEXT("Journal_NoObjective")) : BSLoc::Text(Current), 19.f, nullptr);
	Goal->OnHighlighted = [this, Current, NoteKey]() { ShowNote(Current, BSLoc::Has(NoteKey) ? NoteKey : FName(TEXT("Note_Default"))); };

	Section(TEXT("Journal_Documents"));
	bool bAny = false;
	for (const FName& Doc : Story->GetReadDocuments())
	{
		bAny = true;
		UBSMenuEntry* Entry = AddEntry(List, UBSDocumentPage::GetTitle(Doc), 19.f, [UI, Doc]() { if (UI) { UI->OpenDocument(Doc); } });
		ScrollWith(List, Entry);
		Entry->OnHighlighted = [this, Doc, Scrolled = Entry->OnHighlighted]()
		{
			Scrolled();
			const FBSDocumentRow* Row = FindDocument(Doc);
			ShowNote(Row ? Row->TitleKey : Doc, FName(*(TEXT("Note_") + Doc.ToString())));
		};
	}
	if (!bAny) { List->AddChild(BSUI::Text(WidgetTree, BSLoc::Text(TEXT("Journal_NoDocuments")), EBSFont::Light, 15.f, BSUI::Faint)); }
	AddCloseEntry(List);
}

void UBSJournalPage::ShowNote(FName TitleKey, FName NoteKey)
{
	NoteTitle->SetText(BSLoc::Text(TitleKey));
	NoteText->SetText(BSLoc::Text(NoteKey));
}

// ---- Map ------------------------------------------------------------------------------------------------------

class SBSMapDrawing : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SBSMapDrawing) {}
	SLATE_END_ARGS()

	void Construct(const FArguments&) { SetCanTick(false); }

	void SetContent(const TArray<FBSMapRoom>& InRooms, const TArray<FBSMapDoor>& InDoors)
	{
		Rooms = InRooms;
		Doors = InDoors;
		Invalidate(EInvalidateWidgetReason::Paint);
	}

	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(100.0, 100.0); }

	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& Geometry, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool) const override
	{
		FBox2f All(ForceInit);
		for (const FBSMapRoom& Room : Rooms) { All += Room.Box; }
		if (!All.bIsValid) { return Layer; }

		const FVector2f Size(Geometry.GetLocalSize());
		const FVector2f Extent = All.GetSize();
		// A long corridor lies along the long side of the sheet.
		const bool bTurn = (Extent.X > Extent.Y) != (Size.X > Size.Y);
		const FVector2f Drawn = bTurn ? FVector2f(Extent.Y, Extent.X) : Extent;
		const float Scale = FMath::Min(Size.X / FMath::Max(Drawn.X, 1.f), Size.Y / FMath::Max(Drawn.Y, 1.f));
		const FVector2f Origin = (Size - Drawn * Scale) * 0.5f;
		const auto ToPage = [&](const FVector2f& World)
		{
			const FVector2f P = World - All.Min;
			return Origin + (bTurn ? FVector2f(P.Y, Extent.X - P.X) : P) * Scale;
		};
		const auto Line = [&](TArray<FVector2f> Points, const FLinearColor& Color, float Width)
		{
			FSlateDrawElement::MakeLines(Out, static_cast<uint32>(Layer + 1), Geometry.ToPaintGeometry(), MoveTemp(Points), ESlateDrawEffect::None, Color * Style.GetColorAndOpacityTint(), true, Width); // VERIFY-UE58: FVector2f overload
		};

		const FLinearColor Pencil(0.06f, 0.058f, 0.055f, 0.85f);
		const FSlateFontInfo Font = BSUI::Font(EBSFont::Handwriting, 13.f);
		const TSharedRef<FSlateFontMeasure> Measure = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
		for (const FBSMapRoom& Room : Rooms)
		{
			const FVector2f A = ToPage(Room.Box.Min), B = ToPage(Room.Box.Max);
			const FVector2f Low(FMath::Min(A.X, B.X), FMath::Min(A.Y, B.Y)), High(FMath::Max(A.X, B.X), FMath::Max(A.Y, B.Y));
			const FLinearColor Ink = Room.bHere ? StampRed : Room.bVisited ? Pencil : Pencil * FLinearColor(1.f, 1.f, 1.f, 0.35f);
			// Corners overshoot a little, as lines drawn by hand do.
			constexpr float Over = 3.f;
			Line({ FVector2f(Low.X - Over, Low.Y), FVector2f(High.X + Over, Low.Y) }, Ink, 1.6f);
			Line({ FVector2f(High.X, Low.Y - Over), FVector2f(High.X, High.Y + Over) }, Ink, 1.6f);
			Line({ FVector2f(High.X + Over, High.Y), FVector2f(Low.X - Over, High.Y) }, Ink, 1.6f);
			Line({ FVector2f(Low.X, High.Y + Over), FVector2f(Low.X, Low.Y - Over) }, Ink, 1.6f);
			if (Room.bVisited)
			{
				const FVector2f TextSize(Measure->Measure(Room.Label, Font));
				const FVector2f At = (Low + High - TextSize) * 0.5f;
				FSlateDrawElement::MakeText(Out, static_cast<uint32>(Layer + 2), Geometry.ToPaintGeometry(TextSize, FSlateLayoutTransform(At)), Room.Label, Font, ESlateDrawEffect::None, PenBlue * Style.GetColorAndOpacityTint());
			}
		}
		for (const FBSMapDoor& Door : Doors)
		{
			const FVector2f P = ToPage(Door.At);
			constexpr float R = 5.f;
			if (Door.bLocked)
			{
				Line({ P + FVector2f(-R, -R), P + FVector2f(R, R) }, StampRed, 1.8f);
				Line({ P + FVector2f(-R, R), P + FVector2f(R, -R) }, StampRed, 1.8f);
			}
			else { Line({ P + FVector2f(-R, 0.f), P + FVector2f(0.f, -R), P + FVector2f(R, 0.f), P + FVector2f(0.f, R), P + FVector2f(-R, 0.f) }, Pencil, 1.4f); }
		}
		return Layer + 2;
	}

private:
	TArray<FBSMapRoom> Rooms;
	TArray<FBSMapDoor> Doors;
};

TSharedRef<SWidget> UBSMapDrawing::RebuildWidget()
{
	Drawing = SNew(SBSMapDrawing);
	Drawing->SetContent(Rooms, Doors);
	return Drawing.ToSharedRef();
}

void UBSMapDrawing::SetContent(TArray<FBSMapRoom> InRooms, TArray<FBSMapDoor> InDoors)
{
	Rooms = MoveTemp(InRooms);
	Doors = MoveTemp(InDoors);
	if (Drawing) { Drawing->SetContent(Rooms, Doors); }
}

void UBSMapDrawing::ReleaseSlateResources(bool bReleaseChildren)
{
	Super::ReleaseSlateResources(bReleaseChildren);
	Drawing.Reset();
}

bool UBSMapPage::Collect(TArray<FBSMapRoom>& OutRooms, TArray<FBSMapDoor>& OutDoors) const
{
	UWorld* World = GetWorld();
	const ABSPlayerCharacter* Player = GetPlayer();
	const UBSObjectiveSubsystem* Story = Sub<UBSObjectiveSubsystem>();
	if (!World || !Player || !Story) { return false; }
	const bool bHasPlan = Player->GetInventory()->HasItem(TEXT("MapPiece"));
	// When reality slips, his own handwriting lies: one room carries a name he never wrote.
	const bool bUnreliable = Player->GetReality()->GetStability() < 35.f;
	const FVector Here = Player->GetActorLocation();

	bool bMisnamed = false;
	for (TActorIterator<ABSAreaVolume> It(World); It; ++It)
	{
		const bool bVisited = Story->HasFlag(FName(*(TEXT("Map.") + It->AreaId.ToString())));
		if (!bVisited && !bHasPlan) { continue; }
		const FBox Box = It->GetComponentsBoundingBox(true);
		if (!Box.IsValid) { continue; }
		FBSMapRoom& Room = OutRooms.AddDefaulted_GetRef();
		Room.Box = FBox2f(FVector2f(FVector2D(Box.Min)), FVector2f(FVector2D(Box.Max)));
		Room.bVisited = bVisited;
		Room.bHere = Box.IsInsideOrOn(Here);
		FName Label(*(TEXT("Area_") + It->AreaId.ToString()));
		if (bUnreliable && !bMisnamed && It->AreaId == TEXT("PatientRoom"))
		{
			Label = TEXT("Area_ChildRoom");
			bMisnamed = true;
		}
		Room.Label = BSLoc::Text(Label);
	}
	for (TActorIterator<ABSDoorActor> It(World); It; ++It)
	{
		const FVector At = It->GetActorLocation();
		const bool bKnown = OutRooms.ContainsByPredicate([&At](const FBSMapRoom& Room) { return Room.bVisited && Room.Box.ExpandBy(40.f).IsInside(FVector2f(FVector2D(At))); });
		if (bKnown) { OutDoors.Add({ FVector2f(FVector2D(At)), It->IsLocked() }); }
	}
	return OutRooms.Num() > 0;
}

void UBSMapPage::BuildPage(UCanvasPanel* Canvas)
{
	AddHeader(Canvas, TEXT("Map_Title"));
	TArray<FBSMapRoom> Rooms;
	TArray<FBSMapDoor> Doors;
	if (Collect(Rooms, Doors))
	{
		const FVector2D Size(1240.0, 760.0);
		AddPaper(WidgetTree, Canvas, FVector2D(0.0, 50.0), Size, 0.4f);
		UBSMapDrawing* Drawing = WidgetTree->ConstructWidget<UBSMapDrawing>();
		Drawing->SetContent(MoveTemp(Rooms), MoveTemp(Doors));
		Drawing->SetVisibility(ESlateVisibility::HitTestInvisible);
		Drawing->SetRenderTransformAngle(0.4f);
		BSUI::Place(Canvas, Drawing, PageMiddle, PageMiddle, FVector2D(0.0, 50.0), Size - FVector2D(170.0, 150.0));
		BSUI::Place(Canvas, BSUI::Text(WidgetTree, BSLoc::Text(TEXT("Map_Legend")), EBSFont::Light, 13.f, BSUI::Dim, 60), FVector2D(1.0, 1.0), FVector2D(1.0, 1.0), FVector2D(-90.0, -60.0));
	}
	else { BSUI::Place(Canvas, BSUI::Text(WidgetTree, BSLoc::Text(TEXT("Map_None")), EBSFont::Light, 19.f, BSUI::Dim, 40), PageMiddle, PageMiddle, FVector2D::ZeroVector); }

	UVerticalBox* List = WidgetTree->ConstructWidget<UVerticalBox>();
	BSUI::Place(Canvas, List, FVector2D(0.0, 1.0), FVector2D(0.0, 1.0), FVector2D(120.0, -60.0), FVector2D(220.0, 40.0));
	AddCloseEntry(List);
}

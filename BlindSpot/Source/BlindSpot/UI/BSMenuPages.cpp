#include "UI/BSMenuPages.h"

#include "Audio/BSAudioSubsystem.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Image.h"
#include "Components/ScrollBox.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Core/BSGameInstance.h"
#include "Engine/Texture2D.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Player/BSPlayerController.h"
#include "Save/BSSaveGame.h"
#include "Save/BSSaveSubsystem.h"
#include "Story/BSObjectiveSubsystem.h"
#include "UI/BSGamePages.h"
#include "UI/BSLocalization.h"
#include "UI/BSSettingsPage.h"
#include "UI/BSUISubsystem.h"

namespace
{
	const FName MenuMusic(TEXT("Mus_Menu"));
	const FVector2D MenuTopLeft = FVector2D::ZeroVector;

	UVerticalBox* PlainColumn(UWidgetTree* Tree, UCanvasPanel* Canvas, const FVector2D& Position, const FVector2D& Size)
	{
		UVerticalBox* Box = Tree->ConstructWidget<UVerticalBox>();
		BSUI::Place(Canvas, Box, MenuTopLeft, MenuTopLeft, Position, Size);
		return Box;
	}

	/** Scrolls and keeps clear of the header and the lower edge. */
	UScrollBox* ScrollColumn(UWidgetTree* Tree, UCanvasPanel* Canvas, float Width)
	{
		UScrollBox* Box = Tree->ConstructWidget<UScrollBox>();
		Box->SetScrollBarVisibility(ESlateVisibility::Collapsed);
		UCanvasPanelSlot* BoxSlot = Canvas->AddChildToCanvas(Box);
		BoxSlot->SetAnchors(FAnchors(0.f, 0.f, 0.f, 1.f));
		BoxSlot->SetOffsets(FMargin(120.f, 176.f, Width, 80.f));
		return Box;
	}

	void Gap(UWidgetTree* Tree, UPanelWidget* Parent, float Height)
	{
		USizeBox* Box = Tree->ConstructWidget<USizeBox>();
		Box->SetHeightOverride(Height);
		Parent->AddChild(Box);
	}

	void OpenPage(UBSUISubsystem* UI, TSubclassOf<UBSMenuPage> Class)
	{
		if (UI && UI->PushPage(Class)) { UI->ShowTop(); }
	}

	void OpenConfirm(UBSUISubsystem* UI, FName Question, TFunction<void()> OnYes)
	{
		if (UBSConfirmPage* Page = UI ? Cast<UBSConfirmPage>(UI->PushPage(UBSConfirmPage::StaticClass())) : nullptr)
		{
			Page->Ask(Question, MoveTemp(OnYes));
			UI->ShowTop();
		}
	}

	void OpenSlots(UBSUISubsystem* UI, bool bSaving)
	{
		if (UBSSlotsPage* Page = UI ? Cast<UBSSlotsPage>(UI->PushPage(UBSSlotsPage::StaticClass())) : nullptr)
		{
			Page->SetSaving(bSaving);
			UI->ShowTop();
		}
	}

	FName ChapterKey(int32 Chapter) { return FName(*FString::Printf(TEXT("Chapter_%d"), Chapter)); }
}

// ---- Main menu ------------------------------------------------------------------------------------------------

void UBSMainMenuPage::BuildPage(UCanvasPanel* Canvas)
{
	// The corridor's window wall is behind the type: shade the left, darken the frame.
	UCanvasPanelSlot* Shade = Canvas->AddChildToCanvas(BSUI::Texture(WidgetTree, BSUI::SideShadeTexture(), FLinearColor(0.f, 0.f, 0.f, 0.90f)));
	Shade->SetAnchors(FAnchors(0.f, 0.f, 0.62f, 1.f));
	Shade->SetOffsets(FMargin(0.f));
	BSUI::Stretch(Canvas, BSUI::Texture(WidgetTree, BSUI::VignetteTexture(), FLinearColor(0.f, 0.f, 0.f, 0.75f)));

	UTextBlock* Title = BSUI::Text(WidgetTree, BSLoc::Text(TEXT("Game_Title")), EBSFont::Light, 66.f, BSUI::Cream, 360);
	BSUI::AddShadow(Title);
	BSUI::Place(Canvas, Title, MenuTopLeft, MenuTopLeft, FVector2D(120.0, 96.0));
	UTextBlock* Subtitle = BSUI::Text(WidgetTree, BSLoc::Text(TEXT("Game_Subtitle")), EBSFont::Light, 19.f, BSUI::Dim, 900);
	BSUI::AddShadow(Subtitle);
	BSUI::Place(Canvas, Subtitle, MenuTopLeft, MenuTopLeft, FVector2D(124.0, 204.0));

	UVerticalBox* List = WidgetTree->ConstructWidget<UVerticalBox>();
	BSUI::Place(Canvas, List, FVector2D(0.0, 1.0), FVector2D(0.0, 1.0), FVector2D(120.0, -110.0), FVector2D(460.0, 420.0));

	UBSUISubsystem* UI = GetUI();
	UBSSaveSubsystem* Saves = Sub<UBSSaveSubsystem>();
	UBSGameInstance* Game = Cast<UBSGameInstance>(GetGameInstance());
	const bool bHasSave = Saves && Saves->HasAnySave();
	constexpr float Size = 22.f;

	const auto StartNew = [Saves, Game]()
	{
		if (Saves) { Saves->BeginNewGame(); }
		if (Game) { Game->StartNewGame(); }
	};
	if (bHasSave) { AddEntry(List, BSLoc::Upper(TEXT("Menu_Continue")), Size, [Game]() { if (Game) { Game->ContinueGame(); } }); }
	AddEntry(List, BSLoc::Upper(TEXT("Menu_NewGame")), Size, [UI, bHasSave, StartNew]()
	{
		if (bHasSave) { OpenConfirm(UI, TEXT("Confirm_NewGame"), StartNew); }
		else { StartNew(); }
	});
	if (bHasSave) { AddEntry(List, BSLoc::Upper(TEXT("Menu_Load")), Size, [UI]() { OpenSlots(UI, false); }); }
	AddEntry(List, BSLoc::Upper(TEXT("Menu_Chapters")), Size, [UI]() { OpenPage(UI, UBSChaptersPage::StaticClass()); });
	AddEntry(List, BSLoc::Upper(TEXT("Menu_Settings")), Size, [UI]() { OpenPage(UI, UBSSettingsPage::StaticClass()); });
	AddEntry(List, BSLoc::Upper(TEXT("Menu_Extras")), Size, [UI]() { OpenPage(UI, UBSExtrasPage::StaticClass()); });
	AddEntry(List, BSLoc::Upper(TEXT("Menu_Credits")), Size, [UI]() { OpenPage(UI, UBSCreditsPage::StaticClass()); });
	AddEntry(List, BSLoc::Upper(TEXT("Menu_Quit")), Size, [this, UI]()
	{
		OpenConfirm(UI, TEXT("Confirm_Quit"), [this]() { UKismetSystemLibrary::QuitGame(this, GetOwningPlayer(), EQuitPreference::Quit, false); });
	});

	UTextBlock* Demo = BSUI::Text(WidgetTree, BSLoc::Text(TEXT("Menu_DemoLine")), EBSFont::Light, 12.f, BSUI::Dim, 160);
	BSUI::Place(Canvas, Demo, FVector2D(1.0, 1.0), FVector2D(1.0, 1.0), FVector2D(-70.0, -48.0));

	if (UBSAudioSubsystem* Audio = Sub<UBSAudioSubsystem>()) { Audio->StartLoop(MenuMusic, 3.f); }
}

// ---- Pause ----------------------------------------------------------------------------------------------------

void UBSPausePage::BuildPage(UCanvasPanel* Canvas)
{
	AddHeader(Canvas, TEXT("Pause_Title"));
	UBSUISubsystem* UI = GetUI();
	UBSSaveSubsystem* Saves = Sub<UBSSaveSubsystem>();
	UBSGameInstance* Game = Cast<UBSGameInstance>(GetGameInstance());

	if (const UBSObjectiveSubsystem* Story = Sub<UBSObjectiveSubsystem>())
	{
		if (const FName Current = Story->GetCurrentObjective(); !Current.IsNone())
		{
			BSUI::Place(Canvas, BSUI::Text(WidgetTree, BSLoc::Text(Current), EBSFont::Light, 17.f, BSUI::Dim, 60), MenuTopLeft, MenuTopLeft, FVector2D(120.0, 164.0));
		}
	}

	UVerticalBox* List = PlainColumn(WidgetTree, Canvas, FVector2D(120.0, 230.0), FVector2D(560.0, 520.0));
	constexpr float Size = 22.f;
	AddEntry(List, BSLoc::Text(TEXT("Pause_Resume")), Size, [UI]() { if (UI) { UI->CloseAll(); } });

	FName Reason;
	const bool bCanSave = Saves && Saves->CanSaveManually(Reason);
	AddEntry(List, BSLoc::Text(TEXT("Pause_Save")), Size, [UI]() { OpenSlots(UI, true); }, bCanSave);
	if (!bCanSave && !Reason.IsNone())
	{
		UTextBlock* Why = BSUI::Text(WidgetTree, BSLoc::Text(Reason), EBSFont::Light, 13.f, BSUI::Dim, 40);
		List->AddChildToVerticalBox(Why)->SetPadding(FMargin(0.f, 0.f, 0.f, 6.f));
	}
	AddEntry(List, BSLoc::Text(TEXT("Menu_Load")), Size, [UI]() { OpenSlots(UI, false); }, Saves && Saves->HasAnySave());
	AddEntry(List, BSLoc::Text(TEXT("Menu_Settings")), Size, [UI]() { OpenPage(UI, UBSSettingsPage::StaticClass()); });
	AddEntry(List, BSLoc::Text(TEXT("Menu_ToMain")), Size, [UI, Game]() { OpenConfirm(UI, TEXT("Confirm_ToMain"), [Game]() { if (Game) { Game->ReturnToMainMenu(); } }); });
}

// ---- Confirm --------------------------------------------------------------------------------------------------

void UBSConfirmPage::Ask(FName InQuestion, TFunction<void()> InOnYes)
{
	Question = InQuestion;
	OnYes = MoveTemp(InOnYes);
	FocusIndex = 1; // "No" is the safe default.
}

void UBSConfirmPage::BuildPage(UCanvasPanel* Canvas)
{
	const FVector2D Middle(0.5, 0.5);
	UTextBlock* Text = BSUI::Text(WidgetTree, BSLoc::Text(Question), EBSFont::Light, 23.f, BSUI::Cream, 40);
	Text->SetJustification(ETextJustify::Center);
	Text->SetWrapTextAt(800.f);
	BSUI::Place(Canvas, Text, Middle, FVector2D(0.5, 1.0), FVector2D(0.0, -40.0));
	UVerticalBox* List = WidgetTree->ConstructWidget<UVerticalBox>();
	BSUI::Place(Canvas, List, Middle, FVector2D(0.5, 0.0), FVector2D(0.0, 0.0), FVector2D(180.0, 130.0));
	AddEntry(List, BSLoc::Text(TEXT("Common_Yes")), 21.f, [this]()
	{
		const TFunction<void()> Action = OnYes; // PopPage may release this page.
		if (UBSUISubsystem* UI = GetUI()) { UI->PopPage(); }
		if (Action) { Action(); }
	});
	AddEntry(List, BSLoc::Text(TEXT("Common_No")), 21.f, [this]() { HandleBack(); });
}

// ---- Save slots -----------------------------------------------------------------------------------------------

void UBSSlotsPage::BuildPage(UCanvasPanel* Canvas)
{
	AddHeader(Canvas, bSaving ? TEXT("Save_Title") : TEXT("Load_Title"));
	UScrollBox* List = ScrollColumn(WidgetTree, Canvas, 980.f);
	UBSSaveSubsystem* Saves = Sub<UBSSaveSubsystem>();
	Thumbnails.Reset();
	if (!Saves) { return; }

	for (const FBSSlotInfo& Info : Saves->ListSlots())
	{
		if (bSaving && Info.Slot == UBSSaveSubsystem::AutoSlot) { continue; }
		UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>();
		List->AddChild(Row);

		USizeBox* Frame = WidgetTree->ConstructWidget<USizeBox>();
		Frame->SetWidthOverride(214.f);
		Frame->SetHeightOverride(120.f);
		Frame->SetContent(Info.Thumbnail ? static_cast<UWidget*>(BSUI::Texture(WidgetTree, Info.Thumbnail, FLinearColor(0.85f, 0.85f, 0.85f))) : BSUI::Fill(WidgetTree, FLinearColor(0.02f, 0.02f, 0.02f, 0.8f)));
		Row->AddChildToHorizontalBox(Frame)->SetPadding(FMargin(0.f, 8.f, 30.f, 8.f));
		if (Info.Thumbnail) { Thumbnails.Add(Info.Thumbnail); }

		UVerticalBox* Texts = WidgetTree->ConstructWidget<UVerticalBox>();
		UHorizontalBoxSlot* TextSlot = Row->AddChildToHorizontalBox(Texts);
		TextSlot->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
		TextSlot->SetVerticalAlignment(VAlign_Center);

		const FText Name = Info.Slot == UBSSaveSubsystem::AutoSlot ? BSLoc::Text(TEXT("Save_AutoSlot")) : BSLoc::Format(TEXT("Save_Slot"), { FText::AsNumber(Info.Slot) });
		const bool bUsable = bSaving || Info.bExists;
		UBSMenuEntry* Entry = AddEntry(Texts, Name, 21.f, [this, SlotIndex = Info.Slot, bOccupied = Info.bExists]() { Use(SlotIndex, bOccupied); }, bUsable);
		ScrollWith(List, Entry);

		FText Detail = BSLoc::Text(Info.bDamaged ? TEXT("Save_Damaged") : TEXT("Save_Empty"));
		if (Info.bExists)
		{
			// Day.month.year reads the same in both languages of the game.
			Detail = FText::FromString(FString::Printf(TEXT("%s     %s     %s"), *BSLoc::Text(ChapterKey(Info.Chapter)).ToString(),
				*Info.SavedAt.ToString(TEXT("%d.%m.%Y  %H:%M")), *BSUI::Duration(Info.PlaySeconds).ToString()));
		}
		Texts->AddChildToVerticalBox(BSUI::Text(WidgetTree, Detail, EBSFont::Light, 14.f, BSUI::Dim, 40))->SetPadding(FMargin(0.f, 2.f, 0.f, 0.f));

		if (Info.bExists || Info.bDamaged)
		{
			UBSMenuEntry* Delete = AddEntry(Texts, BSLoc::Text(TEXT("Save_Delete")), 13.f, [this, SlotIndex = Info.Slot]()
			{
				OpenConfirm(GetUI(), TEXT("Confirm_Delete"), [WeakSaves = TWeakObjectPtr<UBSSaveSubsystem>(Sub<UBSSaveSubsystem>()), SlotIndex]() { if (WeakSaves.IsValid()) { WeakSaves->DeleteSlot(SlotIndex); } });
			});
			ScrollWith(List, Delete);
		}
	}
	if (!Message.IsNone()) { List->AddChild(BSUI::Text(WidgetTree, BSLoc::Text(Message), EBSFont::Light, 15.f, BSUI::Amber, 40)); }
	Gap(WidgetTree, List, 18.f);
	ScrollWith(List, AddBackEntry(List));
}

void UBSSlotsPage::Use(int32 SlotIndex, bool bOccupied)
{
	const TWeakObjectPtr<UBSSlotsPage> Weak(this);
	const auto Act = [Weak, SlotIndex]()
	{
		UBSSlotsPage* Page = Weak.Get();
		UBSSaveSubsystem* Saves = Page ? Page->Sub<UBSSaveSubsystem>() : nullptr;
		if (!Saves) { return; }
		if (!Page->bSaving)
		{
			Page->Message = Saves->LoadSlot(SlotIndex) ? NAME_None : FName(TEXT("Load_Failed"));
			if (!Page->Message.IsNone()) { Page->RequestRebuild(); }
			return;
		}
		if (Saves->SaveToSlot(SlotIndex, NAME_None))
		{
			// Back to the game: the thumbnail is taken in the next frame, and the notice belongs to the HUD.
			if (UBSUISubsystem* UI = Page->GetUI())
			{
				UI->CloseAll();
				UI->ShowNotice(TEXT("Save_Done"));
			}
			return;
		}
		Page->Message = TEXT("Save_Failed");
		Page->RequestRebuild();
	};
	const bool bInGame = GetOwningPlayerPawn() != nullptr;
	if (bSaving && bOccupied) { OpenConfirm(GetUI(), TEXT("Confirm_Overwrite"), Act); }
	else if (!bSaving && bInGame) { OpenConfirm(GetUI(), TEXT("Confirm_Load"), Act); }
	else { Act(); }
}

// ---- Chapters -------------------------------------------------------------------------------------------------

void UBSChaptersPage::BuildPage(UCanvasPanel* Canvas)
{
	AddHeader(Canvas, TEXT("Chapters_Title"));
	UScrollBox* List = ScrollColumn(WidgetTree, Canvas, 900.f);
	UBSSaveSubsystem* Saves = Sub<UBSSaveSubsystem>();
	if (!Saves) { return; }
	for (const FBSChapterDef& Chapter : UBSSaveSubsystem::GetChapters())
	{
		const bool bOpen = Saves->IsChapterUnlocked(Chapter.Number);
		const FText Name = BSLoc::Format(TEXT("Chapters_Line"), { FText::AsNumber(Chapter.Number), BSLoc::Text(Chapter.TitleKey) });
		UBSMenuEntry* Entry = AddEntry(List, Name, 22.f, [this, Number = Chapter.Number]()
		{
			OpenConfirm(GetUI(), TEXT("Confirm_Chapter"), [Weak = TWeakObjectPtr<UBSSaveSubsystem>(Sub<UBSSaveSubsystem>()), Number]() { if (Weak.IsValid()) { Weak->StartChapter(Number); } });
		}, bOpen);
		ScrollWith(List, Entry);
		if (!bOpen)
		{
			const FName Why = Chapter.bInDemo ? TEXT("Chapters_NotReached") : TEXT("Chapters_NotInDemo");
			List->AddChild(BSUI::Text(WidgetTree, BSLoc::Text(Why), EBSFont::Light, 12.f, BSUI::Faint, 60));
		}
	}
	Gap(WidgetTree, List, 24.f);
	ScrollWith(List, AddBackEntry(List));
}

// ---- Extras ---------------------------------------------------------------------------------------------------

void UBSExtrasPage::BuildPage(UCanvasPanel* Canvas)
{
	AddHeader(Canvas, TEXT("Menu_Extras"));
	UScrollBox* List = ScrollColumn(WidgetTree, Canvas, 760.f);
	const auto Section = [this, List](FName Key)
	{
		Gap(WidgetTree, List, 20.f);
		List->AddChild(BSUI::Text(WidgetTree, BSLoc::Upper(Key), EBSFont::Light, 14.f, BSUI::Dim, 260));
	};
	const UBSSaveSubsystem* Saves = Sub<UBSSaveSubsystem>();
	const UBSProfileSave* Profile = Saves ? Saves->GetProfile() : nullptr;
	UBSUISubsystem* UI = GetUI();

	Section(TEXT("Extras_Documents"));
	if (!Profile || Profile->SeenDocuments.IsEmpty()) { List->AddChild(BSUI::Text(WidgetTree, BSLoc::Text(TEXT("Extras_NoDocuments")), EBSFont::Light, 15.f, BSUI::Faint)); }
	else
	{
		for (const FName& Doc : Profile->SeenDocuments)
		{
			ScrollWith(List, AddEntry(List, UBSDocumentPage::GetTitle(Doc), 18.f, [UI, Doc]() { if (UI) { UI->OpenDocument(Doc); } }));
		}
	}

	Section(TEXT("Extras_Music"));
	for (const TCHAR* Track : { TEXT("Mus_Menu"), TEXT("Mus_Dread"), TEXT("Mus_Chase"), TEXT("Mus_End") })
	{
		// Played tracks only after the demo; the menu theme is always there.
		const bool bOpen = FName(Track) == MenuMusic || (Profile && Profile->bDemoCompleted);
		ScrollWith(List, AddEntry(List, BSLoc::Text(Track), 18.f, [this, Cue = FName(Track)]() { PlayTrack(Cue); }, bOpen));
	}

	Section(TEXT("Extras_Endings"));
	for (const EBSEnding Ending : { EBSEnding::Oblivion, EBSEnding::Truth, EBSEnding::Loop, EBSEnding::Witness })
	{
		const bool bSeen = Profile && Profile->SeenEndings.Contains(Ending);
		const FName Key(*FString::Printf(TEXT("Ending_%d"), static_cast<int32>(Ending)));
		List->AddChild(BSUI::Text(WidgetTree, bSeen ? BSLoc::Text(Key) : FText::FromString(TEXT("\u2014")), EBSFont::Light, 18.f, bSeen ? BSUI::Cream : BSUI::Faint, 90));
	}
	Gap(WidgetTree, List, 24.f);
	ScrollWith(List, AddBackEntry(List));
}

void UBSExtrasPage::PlayTrack(FName Cue)
{
	UBSAudioSubsystem* Audio = Sub<UBSAudioSubsystem>();
	if (!Audio) { return; }
	Audio->StopLoop(Playing.IsNone() ? MenuMusic : Playing, 1.f);
	Playing = Cue;
	Audio->StartLoop(Cue, 1.f);
}

void UBSExtrasPage::NativeDestruct()
{
	UBSAudioSubsystem* Audio = Sub<UBSAudioSubsystem>();
	if (Audio && !Playing.IsNone() && Playing != MenuMusic)
	{
		Audio->StopLoop(Playing, 1.f);
		Audio->StartLoop(MenuMusic, 2.f);
	}
	Super::NativeDestruct();
}

// ---- Credits --------------------------------------------------------------------------------------------------

void UBSCreditsPage::BuildPage(UCanvasPanel* Canvas)
{
	Offset = 0.f;
	Roll = WidgetTree->ConstructWidget<UVerticalBox>();
	BSUI::Place(Canvas, Roll, FVector2D(0.5, 1.0), FVector2D(0.5, 0.0), FVector2D::ZeroVector);
	const auto Line = [this](const FText& Text, float Size, const FLinearColor& Color, float Before, int32 Spacing)
	{
		UTextBlock* Block = BSUI::Text(WidgetTree, Text, EBSFont::Light, Size, Color, Spacing);
		Block->SetJustification(ETextJustify::Center);
		UVerticalBoxSlot* BlockSlot = Roll->AddChildToVerticalBox(Block);
		BlockSlot->SetHorizontalAlignment(HAlign_Center);
		BlockSlot->SetPadding(FMargin(0.f, Before, 0.f, 0.f));
	};
	Line(BSLoc::Text(TEXT("Game_Title")), 44.f, BSUI::Cream, 0.f, 360);
	Line(BSLoc::Text(TEXT("Game_Subtitle")), 16.f, BSUI::Dim, 10.f, 800);

	// Credits_1_Head / Credits_1_Body, Credits_2_... until a number is missing.
	for (int32 I = 1; BSLoc::Has(FName(*FString::Printf(TEXT("Credits_%d_Head"), I))); ++I)
	{
		Line(BSLoc::Upper(FName(*FString::Printf(TEXT("Credits_%d_Head"), I))), 14.f, BSUI::Dim, 60.f, 260);
		Line(BSLoc::Text(FName(*FString::Printf(TEXT("Credits_%d_Body"), I))), 20.f, BSUI::Cream, 12.f, 40);
	}

	UVerticalBox* Corner = WidgetTree->ConstructWidget<UVerticalBox>();
	BSUI::Place(Canvas, Corner, FVector2D(0.0, 1.0), FVector2D(0.0, 1.0), FVector2D(120.0, -60.0), FVector2D(240.0, 40.0));
	AddBackEntry(Corner);
}

void UBSCreditsPage::NativeTick(const FGeometry& Geometry, float DeltaTime)
{
	Super::NativeTick(Geometry, DeltaTime);
	if (!Roll) { return; }
	const float Height = static_cast<float>(Geometry.GetLocalSize().Y);
	const float Total = Height + static_cast<float>(Roll->GetDesiredSize().Y);
	Offset += DeltaTime * 46.f;
	if (Offset > Total) { Offset = 0.f; }
	Roll->SetRenderTranslation(FVector2D(0.0, -Offset));
}

// ---- Death and end --------------------------------------------------------------------------------------------

void UBSDeathPage::BuildPage(UCanvasPanel* Canvas)
{
	const FVector2D Middle(0.5, 0.5);
	UTextBlock* Text = BSUI::Text(WidgetTree, BSLoc::Text(TEXT("Death_Line")), EBSFont::Light, 27.f, BSUI::Cream, 160);
	BSUI::Place(Canvas, Text, Middle, FVector2D(0.5, 1.0), FVector2D(0.0, -70.0));
	UVerticalBox* List = WidgetTree->ConstructWidget<UVerticalBox>();
	BSUI::Place(Canvas, List, Middle, FVector2D(0.5, 0.0), FVector2D(0.0, 0.0), FVector2D(380.0, 200.0));

	UBSSaveSubsystem* Saves = Sub<UBSSaveSubsystem>();
	UBSGameInstance* Game = Cast<UBSGameInstance>(GetGameInstance());
	const bool bHasSave = Saves && Saves->HasAnySave();
	AddEntry(List, BSLoc::Text(bHasSave ? TEXT("Death_Retry") : TEXT("Death_Restart")), 21.f, [Game, Saves, bHasSave]()
	{
		if (!bHasSave && Saves) { Saves->BeginNewGame(); }
		if (Game) { Game->ContinueGame(); }
	});
	AddEntry(List, BSLoc::Text(TEXT("Menu_ToMain")), 21.f, [Game]() { if (Game) { Game->ReturnToMainMenu(); } });
}

void UBSDemoCompletePage::BuildPage(UCanvasPanel* Canvas)
{
	const FVector2D Middle(0.5, 0.5);
	UTextBlock* Title = BSUI::Text(WidgetTree, BSLoc::Text(TEXT("Game_Title")), EBSFont::Light, 54.f, BSUI::Cream, 420);
	BSUI::Place(Canvas, Title, Middle, FVector2D(0.5, 1.0), FVector2D(0.0, -110.0));
	UTextBlock* Text = BSUI::Text(WidgetTree, BSLoc::Text(TEXT("Demo_EndText")), EBSFont::Light, 19.f, BSUI::Dim, 40);
	Text->SetJustification(ETextJustify::Center);
	Text->SetWrapTextAt(820.f);
	BSUI::Place(Canvas, Text, Middle, FVector2D(0.5, 0.0), FVector2D(0.0, -70.0));
	if (const UBSSaveSubsystem* Saves = Sub<UBSSaveSubsystem>())
	{
		UTextBlock* Time = BSUI::Text(WidgetTree, BSLoc::Format(TEXT("Demo_Time"), { BSUI::Duration(Saves->GetPlaySeconds()) }), EBSFont::Light, 15.f, BSUI::Faint, 80);
		BSUI::Place(Canvas, Time, Middle, FVector2D(0.5, 0.0), FVector2D(0.0, 60.0));
	}

	UVerticalBox* List = WidgetTree->ConstructWidget<UVerticalBox>();
	BSUI::Place(Canvas, List, Middle, FVector2D(0.5, 0.0), FVector2D(0.0, 130.0), FVector2D(380.0, 160.0));
	UBSGameInstance* Game = Cast<UBSGameInstance>(GetGameInstance());
	UBSUISubsystem* UI = GetUI();
	AddEntry(List, BSLoc::Text(TEXT("Menu_ToMain")), 21.f, [Game]() { if (Game) { Game->ReturnToMainMenu(); } });
	AddEntry(List, BSLoc::Text(TEXT("Menu_Credits")), 21.f, [UI]() { OpenPage(UI, UBSCreditsPage::StaticClass()); });
}

#include "UI/BSMenuPage.h"

#include "Audio/BSAudioSubsystem.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Overlay.h"
#include "Components/OverlaySlot.h"
#include "Components/ScrollBox.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Framework/Application/SlateApplication.h"
#include "Player/BSInputConfig.h"
#include "Player/BSPlayerController.h"
#include "UI/BSLocalization.h"
#include "UI/BSUISubsystem.h"

namespace
{
	const FLinearColor SelectedColor(0.66f, 0.20f, 0.15f, 1.f);
	constexpr float MarkerWidth = 26.f;
	constexpr float BarWidth = 190.f;
}

// ---- Entry ----------------------------------------------------------------------------------------------------

UBSMenuEntry::UBSMenuEntry(const FObjectInitializer& Initializer) : Super(Initializer)
{
	SetIsFocusable(true);
}

void UBSMenuEntry::Setup(const FText& InLabel, float InSize, bool bInEnabled)
{
	LabelText = InLabel;
	Size = InSize;
	bUsable = bInEnabled;
	SetIsEnabled(bInEnabled);
}

void UBSMenuEntry::SetupValue(TFunction<FText()> InGetValue, TFunction<void(int32)> InStep, TFunction<float()> InGetFraction)
{
	GetValue = MoveTemp(InGetValue);
	StepValue = MoveTemp(InStep);
	GetFraction = MoveTemp(InGetFraction);
}

TSharedRef<SWidget> UBSMenuEntry::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		UBorder* Hit = BSUI::Fill(WidgetTree, FLinearColor::Transparent); // Full-width mouse target.
		Hit->SetPadding(FMargin(0.f, Size * 0.22f));
		WidgetTree->RootWidget = Hit;
		UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>();
		Hit->SetContent(Row);

		Marker = WidgetTree->ConstructWidget<USizeBox>();
		Marker->SetHeightOverride(1.f);
		Marker->SetWidthOverride(0.f);
		Marker->SetContent(BSUI::Fill(WidgetTree, SelectedColor));
		Row->AddChildToHorizontalBox(Marker)->SetVerticalAlignment(VAlign_Center);

		Label = BSUI::Text(WidgetTree, LabelText, EBSFont::Light, Size, bUsable ? BSUI::Cream : BSUI::Faint, 90);
		BSUI::AddShadow(Label, 0.6f);
		UHorizontalBoxSlot* LabelSlot = Row->AddChildToHorizontalBox(Label);
		LabelSlot->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
		LabelSlot->SetVerticalAlignment(VAlign_Center);

		if (GetValue)
		{
			UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>();
			Value = BSUI::Text(WidgetTree, FText::GetEmpty(), EBSFont::Light, Size, BSUI::Dim, 40);
			Column->AddChildToVerticalBox(Value)->SetHorizontalAlignment(HAlign_Right);
			if (GetFraction)
			{
				USizeBox* BaseLine = WidgetTree->ConstructWidget<USizeBox>();
				BaseLine->SetHeightOverride(1.f);
				BaseLine->SetContent(BSUI::Fill(WidgetTree, BSUI::Faint));
				Bar = WidgetTree->ConstructWidget<USizeBox>();
				Bar->SetHeightOverride(1.f);
				Bar->SetContent(BSUI::Fill(WidgetTree, BSUI::Dim));

				UOverlay* Lines = WidgetTree->ConstructWidget<UOverlay>();
				Lines->AddChildToOverlay(BaseLine)->SetHorizontalAlignment(HAlign_Fill);
				Lines->AddChildToOverlay(Bar)->SetHorizontalAlignment(HAlign_Left);
				USizeBox* Track = WidgetTree->ConstructWidget<USizeBox>();
				Track->SetWidthOverride(BarWidth);
				Track->SetContent(Lines);
				Column->AddChildToVerticalBox(Track)->SetHorizontalAlignment(HAlign_Right);
			}
			Row->AddChildToHorizontalBox(Column)->SetVerticalAlignment(VAlign_Center);
			RefreshValue();
		}
	}
	return Super::RebuildWidget();
}

void UBSMenuEntry::RefreshValue()
{
	if (Value && GetValue)
	{
		const FString Text = GetValue().ToString();
		Value->SetText(FText::FromString(StepValue ? TEXT("\u2039  ") + Text + TEXT("  \u203A") : Text));
	}
	if (Bar && GetFraction) { Bar->SetWidthOverride(BarWidth * FMath::Clamp(GetFraction(), 0.f, 1.f)); }
}

void UBSMenuEntry::SetLabel(const FText& InLabel)
{
	LabelText = InLabel;
	if (Label) { Label->SetText(InLabel); }
}

void UBSMenuEntry::NativeTick(const FGeometry& Geometry, float DeltaTime)
{
	Super::NativeTick(Geometry, DeltaTime);
	const float Target = HasKeyboardFocus() && bUsable ? 1.f : 0.f;
	if (Highlight == Target || !Label) { return; }
	Highlight = FMath::FInterpConstantTo(Highlight, Target, DeltaTime, 6.f);
	const float Eased = FMath::SmoothStep(0.f, 1.f, Highlight);
	Marker->SetWidthOverride(MarkerWidth * Eased);
	Label->SetRenderTranslation(FVector2D(8.0 * Eased, 0.0));
	Label->SetColorAndOpacity(FSlateColor(FMath::Lerp(bUsable ? BSUI::Cream : BSUI::Faint, SelectedColor, Eased)));
	if (Value) { Value->SetColorAndOpacity(FSlateColor(FMath::Lerp(BSUI::Dim, BSUI::Cream, Eased))); }
}

void UBSMenuEntry::PlayUiSound(FName Cue) const
{
	const UGameInstance* Game = GetGameInstance();
	if (UBSAudioSubsystem* Audio = Game ? Game->GetSubsystem<UBSAudioSubsystem>() : nullptr) { Audio->PlayCue2D(Cue); }
}

void UBSMenuEntry::NativeOnAddedToFocusPath(const FFocusEvent& Event)
{
	Super::NativeOnAddedToFocusPath(Event);
	if (!bSilentFocus) { PlayUiSound(TEXT("Ui_Hover")); }
	bSilentFocus = false;
	if (OnHighlighted) { OnHighlighted(); }
}

void UBSMenuEntry::NativeOnMouseEnter(const FGeometry& Geometry, const FPointerEvent& Event)
{
	Super::NativeOnMouseEnter(Geometry, Event);
	if (bUsable && !HasKeyboardFocus()) { SetKeyboardFocus(); }
}

FReply UBSMenuEntry::NativeOnMouseButtonDown(const FGeometry&, const FPointerEvent& Event)
{
	return Event.GetEffectingButton() == EKeys::LeftMouseButton ? FReply::Handled() : FReply::Unhandled();
}

FReply UBSMenuEntry::NativeOnMouseButtonUp(const FGeometry& Geometry, const FPointerEvent& Event)
{
	if (Event.GetEffectingButton() != EKeys::LeftMouseButton || !Geometry.IsUnderLocation(Event.GetScreenSpacePosition())) { return FReply::Unhandled(); }
	if (StepValue && Value)
	{
		const FGeometry& Box = Value->GetCachedGeometry();
		Step(Box.AbsoluteToLocal(Event.GetScreenSpacePosition()).X < Box.GetLocalSize().X * 0.5 ? -1 : 1);
	}
	else { Choose(); }
	return FReply::Handled();
}

FReply UBSMenuEntry::NativeOnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event)
{
	if (FSlateApplication::Get().GetNavigationActionFromKey(Event) == EUINavigationAction::Accept)
	{
		if (!Event.IsRepeat())
		{
			if (OnChosen) { Choose(); }
			else { Step(1); }
		}
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(Geometry, Event);
}

FNavigationReply UBSMenuEntry::NativeOnNavigation(const FGeometry& Geometry, const FNavigationEvent& Event, const FNavigationReply& Default)
{
	const EUINavigation Direction = Event.GetNavigationType();
	if (StepValue && (Direction == EUINavigation::Left || Direction == EUINavigation::Right))
	{
		Step(Direction == EUINavigation::Left ? -1 : 1);
		return FNavigationReply::Stop();
	}
	return Super::NativeOnNavigation(Geometry, Event, Default);
}

void UBSMenuEntry::Choose()
{
	if (!bUsable || !OnChosen) { return; }
	PlayUiSound(TEXT("Ui_Click"));
	OnChosen();
}

void UBSMenuEntry::Step(int32 Direction)
{
	if (!bUsable || !StepValue) { return; }
	PlayUiSound(TEXT("Ui_Hover"));
	StepValue(Direction);
	RefreshValue();
}

// ---- Page -----------------------------------------------------------------------------------------------------

UBSMenuPage::UBSMenuPage(const FObjectInitializer& Initializer) : Super(Initializer)
{
	SetIsFocusable(true);
}

TSharedRef<SWidget> UBSMenuPage::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		Root = WidgetTree->ConstructWidget<UCanvasPanel>();
		WidgetTree->RootWidget = Root;
		Fill();
	}
	return Super::RebuildWidget();
}

void UBSMenuPage::Fill()
{
	Root->ClearChildren();
	Entries.Reset();
	UBorder* Backdrop = BSUI::Fill(WidgetTree, GetBackdrop());
	Backdrop->SetVisibility(ESlateVisibility::Visible); // Clicks beside the text must not reach the game viewport.
	BSUI::Stretch(Root, Backdrop);
	BuildPage(Root);
	LinkEntries();
	bFocusWanted = true;
}

void UBSMenuPage::LinkEntries()
{
	TArray<UBSMenuEntry*> Usable;
	for (UBSMenuEntry* Entry : Entries) { if (Entry && Entry->IsUsable()) { Usable.Add(Entry); } }
	for (int32 I = 0; I < Usable.Num(); ++I)
	{
		Usable[I]->SetNavigationRuleExplicit(EUINavigation::Up, Usable[(I + Usable.Num() - 1) % Usable.Num()]);
		Usable[I]->SetNavigationRuleExplicit(EUINavigation::Down, Usable[(I + 1) % Usable.Num()]);
	}
}

void UBSMenuPage::NativeTick(const FGeometry& Geometry, float DeltaTime)
{
	Super::NativeTick(Geometry, DeltaTime);
	if (bRebuildWanted)
	{
		bRebuildWanted = false;
		Fill();
		return; // The new widgets are not in the hit grid until the next frame.
	}
	if (Appear < 1.f)
	{
		Appear = FMath::Min(1.f, Appear + DeltaTime / 0.35f);
		SetRenderOpacity(FMath::SmoothStep(0.f, 1.f, Appear));
	}
	for (int32 I = 0; I < Entries.Num(); ++I) { if (Entries[I] && Entries[I]->HasKeyboardFocus()) { FocusIndex = I; } }

	if (bFocusWanted)
	{
		UBSMenuEntry* Target = Entries.IsValidIndex(FocusIndex) && Entries[FocusIndex]->IsUsable() ? Entries[FocusIndex].Get() : nullptr;
		for (int32 I = 0; !Target && I < Entries.Num(); ++I) { if (Entries[I]->IsUsable()) { Target = Entries[I]; } }
		if (!Target) { SetKeyboardFocus(); }
		else if (!Target->HasKeyboardFocus())
		{
			Target->bSilentFocus = true;
			Target->SetKeyboardFocus();
		}
		bFocusWanted = Target ? !Target->HasKeyboardFocus() : !HasKeyboardFocus();
	}
}

void UBSMenuPage::HandleBack()
{
	if (UBSAudioSubsystem* Audio = Sub<UBSAudioSubsystem>()) { Audio->PlayCue2D(TEXT("Ui_Back")); }
	if (UBSUISubsystem* UI = GetUI()) { UI->PopPage(); }
}

FReply UBSMenuPage::NativeOnPreviewKeyDown(const FGeometry& Geometry, const FKeyEvent& Event)
{
	const FKey Key = Event.GetKey();
	if (Key == EKeys::Escape || Key == EKeys::Gamepad_FaceButton_Right)
	{
		if (!Event.IsRepeat()) { HandleBack(); }
		return FReply::Handled();
	}

	// The key that opened a screen closes it too. Handled here because Slate would use Tab for navigation.
	UBSUISubsystem* UI = GetUI();
	const ABSPlayerController* Controller = UI ? UI->GetPlayerController() : nullptr;
	const UBSInputConfig* Input = Controller && Controller->GetPawn() ? Controller->GetInputConfig() : nullptr;
	const bool bAccept = FSlateApplication::Get().GetNavigationActionFromKey(Event) == EUINavigationAction::Accept;
	if (Input && !bAccept && !Event.IsRepeat())
	{
		const auto Is = [Input, Key](const TCHAR* Action) { return Key == Input->GetKey(Action, false) || Key == Input->GetKey(Action, true); };
		if (Is(TEXT("Inventory"))) { UI->ToggleInventory(); return FReply::Handled(); }
		if (Is(TEXT("Journal"))) { UI->ToggleJournal(); return FReply::Handled(); }
		if (Is(TEXT("Map"))) { UI->ToggleMap(); return FReply::Handled(); }
	}
	return Super::NativeOnPreviewKeyDown(Geometry, Event);
}

FReply UBSMenuPage::NativeOnMouseButtonDown(const FGeometry&, const FPointerEvent&)
{
	bFocusWanted = true;
	return FReply::Handled();
}

UBSMenuEntry* UBSMenuPage::AddEntry(UPanelWidget* Parent, const FText& InLabel, float InSize, TFunction<void()> Action, bool bEnabled)
{
	UBSMenuEntry* Entry = CreateWidget<UBSMenuEntry>(this, UBSMenuEntry::StaticClass());
	Entry->Setup(InLabel, InSize, bEnabled);
	Entry->OnChosen = MoveTemp(Action);
	Parent->AddChild(Entry);
	Entries.Add(Entry);
	return Entry;
}

UBSMenuEntry* UBSMenuPage::AddBackEntry(UPanelWidget* Parent)
{
	return AddEntry(Parent, BSLoc::Text(TEXT("Menu_Back")), 17.f, [this]() { HandleBack(); });
}

void UBSMenuPage::AddHeader(UCanvasPanel* Canvas, FName TitleKey)
{
	UTextBlock* Title = BSUI::Text(WidgetTree, BSLoc::Upper(TitleKey), EBSFont::Light, 30.f, BSUI::Cream, 320);
	BSUI::AddShadow(Title);
	BSUI::Place(Canvas, Title, FVector2D(0.0, 0.0), FVector2D::ZeroVector, FVector2D(120.0, 84.0));
	BSUI::Place(Canvas, BSUI::Fill(WidgetTree, BSUI::Faint), FVector2D::ZeroVector, FVector2D::ZeroVector, FVector2D(120.0, 146.0), FVector2D(520.0, 1.0));
}

void UBSMenuPage::ScrollWith(UScrollBox* Box, UBSMenuEntry* Entry)
{
	const TWeakObjectPtr<UScrollBox> WeakBox(Box);
	const TWeakObjectPtr<UBSMenuEntry> WeakEntry(Entry);
	Entry->OnHighlighted = [WeakBox, WeakEntry]()
	{
		if (WeakBox.IsValid() && WeakEntry.IsValid()) { WeakBox->ScrollWidgetIntoView(WeakEntry.Get(), true, EDescendantScrollDestination::IntoView, 40.f); }
	};
}

UBSUISubsystem* UBSMenuPage::GetUI() const { return Sub<UBSUISubsystem>(); }

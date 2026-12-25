#include "UI/BSHUDWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/BorderSlot.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Image.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Environment/BSVariantSubsystem.h"
#include "Horror/BSHorrorDirector.h"
#include "Horror/BSRealityComponent.h"
#include "Player/BSFlashlightComponent.h"
#include "Player/BSPlayerCharacter.h"
#include "Rendering/DrawElements.h"
#include "Story/BSObjectiveSubsystem.h"
#include "UI/BSLocalization.h"
#include "UI/BSSettingsSubsystem.h"
#include "UI/BSUIStyle.h"
#include "Widgets/SLeafWidget.h"

// ---- Ring -----------------------------------------------------------------------------------------------------

class SBSRing : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SBSRing) {}
	SLATE_END_ARGS()

	void Construct(const FArguments&) { SetCanTick(false); }

	void SetProgress(float In)
	{
		Progress = In;
		Invalidate(EInvalidateWidgetReason::Paint);
	}

	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(40.0, 40.0); }

	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& Geometry, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool) const override
	{
		if (Progress <= 0.f) { return Layer; }
		constexpr int32 Segments = 48;
		const FVector2f Centre = FVector2f(Geometry.GetLocalSize()) * 0.5f;
		const float Radius = FMath::Min(Centre.X, Centre.Y) - 2.f;
		const auto Arc = [&](float Part, const FLinearColor& Color, int32 AtLayer)
		{
			TArray<FVector2f> Points;
			const int32 Count = FMath::Max(1, FMath::CeilToInt32(Segments * Part));
			for (int32 I = 0; I <= Count; ++I)
			{
				const float Angle = UE_TWO_PI * Part * static_cast<float>(I) / static_cast<float>(Count) - UE_HALF_PI;
				Points.Add(Centre + FVector2f(FMath::Cos(Angle), FMath::Sin(Angle)) * Radius);
			}
			FSlateDrawElement::MakeLines(Out, AtLayer, Geometry.ToPaintGeometry(), Points, ESlateDrawEffect::None, Color * Style.GetColorAndOpacityTint(), true, 1.5f); // VERIFY-UE58: FVector2f overload
		};
		Arc(1.f, BSUI::Faint, Layer + 1);
		Arc(FMath::Clamp(Progress, 0.f, 1.f), BSUI::Cream, Layer + 2);
		return Layer + 2;
	}

private:
	float Progress = 0.f;
};

TSharedRef<SWidget> UBSRing::RebuildWidget()
{
	Ring = SNew(SBSRing);
	Ring->SetProgress(Progress);
	return Ring.ToSharedRef();
}

void UBSRing::ReleaseSlateResources(bool bReleaseChildren)
{
	Super::ReleaseSlateResources(bReleaseChildren);
	Ring.Reset();
}

void UBSRing::SetProgress(float Progress01)
{
	if (Progress == Progress01) { return; }
	Progress = Progress01;
	if (Ring) { Ring->SetProgress(Progress); }
}

bool FBSTimedLine::Advance(float DeltaTime, float FadeSeconds)
{
	Remaining = FMath::Max(0.f, Remaining - DeltaTime);
	Alpha = FMath::FInterpConstantTo(Alpha, Remaining > 0.f ? 1.f : 0.f, DeltaTime, 1.f / FadeSeconds);
	return Alpha > 0.f;
}

// ---- HUD ------------------------------------------------------------------------------------------------------

TSharedRef<SWidget> UBSHUDWidget::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>();
		WidgetTree->RootWidget = Canvas;

		Vignette = BSUI::Texture(WidgetTree, BSUI::VignetteTexture(), FLinearColor::Transparent);
		BSUI::Stretch(Canvas, Vignette);

		const FVector2D Middle(0.5, 0.5);
		Dot = WidgetTree->ConstructWidget<UImage>();
		FSlateBrush Round;
		Round.DrawAs = ESlateBrushDrawType::RoundedBox;
		Round.OutlineSettings.RoundingType = ESlateBrushRoundingType::HalfHeightRadius;
		Dot->SetBrush(Round);
		Dot->SetVisibility(ESlateVisibility::HitTestInvisible);
		BSUI::Place(Canvas, Dot, Middle, Middle, FVector2D::ZeroVector, FVector2D(4.0, 4.0));

		Ring = WidgetTree->ConstructWidget<UBSRing>();
		Ring->SetVisibility(ESlateVisibility::HitTestInvisible);
		BSUI::Place(Canvas, Ring, Middle, Middle, FVector2D::ZeroVector, FVector2D(40.0, 40.0));

		Prompt = BSUI::Text(WidgetTree, FText::GetEmpty(), EBSFont::Light, 16.f, BSUI::Cream, 60);
		BSUI::AddShadow(Prompt);
		Prompt->SetJustification(ETextJustify::Center);
		BSUI::Place(Canvas, Prompt, Middle, FVector2D(0.5, 0.0), FVector2D(0.0, 38.0));

		Objective = BSUI::Text(WidgetTree, FText::GetEmpty(), EBSFont::Light, 19.f, BSUI::Cream, 80);
		BSUI::AddShadow(Objective);
		BSUI::Place(Canvas, Objective, FVector2D::ZeroVector, FVector2D::ZeroVector, FVector2D(90.0, 78.0));

		Notice = BSUI::Text(WidgetTree, FText::GetEmpty(), EBSFont::Light, 14.f, BSUI::Dim, 80);
		BSUI::AddShadow(Notice);
		BSUI::Place(Canvas, Notice, FVector2D(0.0, 1.0), FVector2D(0.0, 1.0), FVector2D(90.0, -70.0));

		SubtitleBack = BSUI::Fill(WidgetTree, FLinearColor(0.f, 0.f, 0.f, 0.45f));
		SubtitleBack->SetPadding(FMargin(16.f, 6.f));
		SubtitleBack->SetVisibility(ESlateVisibility::HitTestInvisible);
		Subtitle = BSUI::Text(WidgetTree, FText::GetEmpty(), EBSFont::Regular, 20.f, FLinearColor(0.88f, 0.87f, 0.83f), 0);
		Subtitle->SetJustification(ETextJustify::Center);
		SubtitleBack->SetContent(Subtitle);
		BSUI::Place(Canvas, SubtitleBack, FVector2D(0.5, 1.0), FVector2D(0.5, 1.0), FVector2D(0.0, -96.0));

		Battery = BSUI::Fill(WidgetTree, FLinearColor(0.f, 0.f, 0.f, 0.5f));
		Battery->SetVisibility(ESlateVisibility::HitTestInvisible);
		BatteryFill = WidgetTree->ConstructWidget<USizeBox>();
		BatteryFill->SetContent(BSUI::Fill(WidgetTree, BSUI::Amber));
		Battery->SetContent(BatteryFill);
		if (UBorderSlot* FillSlot = Cast<UBorderSlot>(BatteryFill->Slot)) { FillSlot->SetHorizontalAlignment(HAlign_Left); }
		BSUI::Place(Canvas, Battery, FVector2D(1.0, 1.0), FVector2D(1.0, 1.0), FVector2D(-90.0, -70.0), FVector2D(72.0, 3.0));

		for (UWidget* Widget : TArray<UWidget*>{ Prompt, Objective, Notice, SubtitleBack, Battery }) { Widget->SetRenderOpacity(0.f); }
		Dot->SetRenderOpacity(0.f);
		RefreshTexts();
	}
	return Super::RebuildWidget();
}

void UBSHUDWidget::ShowSubtitle(FName Key, float Seconds)
{
	const UBSSettingsSubsystem* Settings = GetGameInstance() ? GetGameInstance()->GetSubsystem<UBSSettingsSubsystem>() : nullptr;
	if (Settings && !Settings->Get().bSubtitles) { return; }
	SubtitleLine.Show(Key, Seconds > 0.f ? Seconds : 3.f);
	const float Scale = Settings ? Settings->Get().SubtitleScale : 1.f;
	if (Subtitle)
	{
		Subtitle->SetFont(BSUI::Font(EBSFont::Regular, 20.f * Scale));
		Subtitle->SetWrapTextAt(1050.f);
	}
	RefreshTexts();
}

void UBSHUDWidget::ShowObjective(FName Key)
{
	ObjectiveLine.Show(Key, 7.f);
	RefreshTexts();
}

void UBSHUDWidget::ShowNotice(FName Key, float Seconds)
{
	NoticeLine.Show(Key, Seconds);
	RefreshTexts();
}

void UBSHUDWidget::RefreshTexts()
{
	if (!Subtitle) { return; }
	Subtitle->SetText(BSLoc::Text(SubtitleLine.Key));
	Objective->SetText(BSLoc::Text(ObjectiveLine.Key));
	Notice->SetText(BSLoc::Text(NoticeLine.Key));
}

void UBSHUDWidget::SetPrompt(const FText& Text)
{
	bPrompt = !Text.IsEmpty();
	if (bPrompt && Prompt) { Prompt->SetText(Text); } // The old text stays while it fades out.
}

void UBSHUDWidget::SetHoldProgress(float Progress01)
{
	if (Ring) { Ring->SetProgress(Progress01); }
}

void UBSHUDWidget::PollPlayer()
{
	const ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(GetOwningPlayerPawn());
	const UWorld* World = GetWorld();
	if (!Player || !World)
	{
		HurtTarget = FearTarget = 0.f;
		return;
	}

	const UBSFlashlightComponent* Flashlight = Player->GetFlashlight();
	const float Level = Flashlight->GetBattery01();
	if (Level > BatteryLevel + 0.05f) { BatterySeconds = 3.f; } // Fresh battery: confirm it once.
	if (Flashlight->IsOwned() && Flashlight->IsOn() && Level < 0.22f) { BatterySeconds = 0.5f; }
	BatteryLevel = Level;
	BatteryFill->SetWidthOverride(72.f * Level);

	HurtTarget = 1.f - FMath::Clamp(Player->GetHealth() / 100.f, 0.f, 1.f);
	const UBSHorrorDirector* Director = World->GetSubsystem<UBSHorrorDirector>();
	const float Tension = Director ? Director->GetTension() / 100.f : 0.f;
	const float Instability = 1.f - Player->GetReality()->GetStability() / 100.f;
	FearTarget = FMath::Clamp(FMath::Max((Tension - 0.55f) / 0.45f, (Instability - 0.4f) / 0.6f), 0.f, 1.f);

	// The map draws only rooms Aras has been in.
	const UBSVariantSubsystem* Variants = World->GetSubsystem<UBSVariantSubsystem>();
	UBSObjectiveSubsystem* Story = GetGameInstance()->GetSubsystem<UBSObjectiveSubsystem>();
	const FName Area = Variants ? Variants->GetPlayerArea() : NAME_None;
	if (Story && !Area.IsNone())
	{
		const FName Flag(*(TEXT("Map.") + Area.ToString()));
		if (!Story->HasFlag(Flag)) { Story->SetFlag(Flag); }
	}
}

void UBSHUDWidget::NativeTick(const FGeometry& Geometry, float DeltaTime)
{
	Super::NativeTick(Geometry, DeltaTime);
	if (!Subtitle) { return; }
	PollDelay -= DeltaTime;
	if (PollDelay <= 0.f)
	{
		PollDelay = 0.2f;
		PollPlayer();
	}

	SubtitleLine.Advance(DeltaTime, 0.15f);
	SubtitleBack->SetRenderOpacity(SubtitleLine.Alpha);
	ObjectiveLine.Advance(DeltaTime, 1.2f);
	Objective->SetRenderOpacity(ObjectiveLine.Alpha);
	NoticeLine.Advance(DeltaTime, 0.6f);
	Notice->SetRenderOpacity(NoticeLine.Alpha);

	PromptAlpha = FMath::FInterpConstantTo(PromptAlpha, bPrompt ? 1.f : 0.f, DeltaTime, 7.f);
	Prompt->SetRenderOpacity(PromptAlpha);
	Dot->SetRenderOpacity(GetOwningPlayerPawn() ? 0.22f + 0.6f * PromptAlpha : 0.f);

	BatterySeconds = FMath::Max(0.f, BatterySeconds - DeltaTime);
	BatteryAlpha = FMath::FInterpConstantTo(BatteryAlpha, BatterySeconds > 0.f ? 1.f : 0.f, DeltaTime, 2.f);
	Battery->SetRenderOpacity(BatteryAlpha);

	Hurt = FMath::FInterpTo(Hurt, HurtTarget, DeltaTime, 4.f);
	Fear = FMath::FInterpTo(Fear, FearTarget, DeltaTime, 1.2f);
	const float Weight = FMath::Clamp(Hurt * 0.85f + Fear * 0.55f, 0.f, 0.92f);
	Vignette->SetColorAndOpacity(FLinearColor(0.10f * Hurt, 0.004f * Hurt, 0.003f * Hurt, Weight));
}

// ---- Overlay --------------------------------------------------------------------------------------------------

TSharedRef<SWidget> UBSOverlayWidget::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>();
		WidgetTree->RootWidget = Canvas;
		Black = BSUI::Fill(WidgetTree, FLinearColor::Black);
		Black->SetVisibility(ESlateVisibility::HitTestInvisible);
		Black->SetRenderOpacity(Fade);
		BSUI::Stretch(Canvas, Black);

		const FVector2D Middle(0.5, 0.5);
		Title = BSUI::Text(WidgetTree, FText::GetEmpty(), EBSFont::Light, 58.f, BSUI::Cream, 420);
		BSUI::AddShadow(Title);
		Title->SetRenderOpacity(0.f);
		BSUI::Place(Canvas, Title, Middle, FVector2D(0.5, 1.0), FVector2D(0.0, 0.0));
		Sub = BSUI::Text(WidgetTree, FText::GetEmpty(), EBSFont::Light, 19.f, BSUI::Dim, 500);
		BSUI::AddShadow(Sub);
		Sub->SetRenderOpacity(0.f);
		BSUI::Place(Canvas, Sub, Middle, FVector2D(0.5, 0.0), FVector2D(0.0, 18.0));
		RefreshTexts();
	}
	return Super::RebuildWidget();
}

void UBSOverlayWidget::SetFade(float Alpha)
{
	Fade = FadeTarget = Alpha;
	if (Black) { Black->SetRenderOpacity(Fade); }
}

void UBSOverlayWidget::FadeTo(float Alpha, float Seconds)
{
	FadeTarget = FMath::Clamp(Alpha, 0.f, 1.f);
	FadeSpeed = Seconds > KINDA_SMALL_NUMBER ? FMath::Abs(FadeTarget - Fade) / Seconds : 0.f;
	if (FadeSpeed <= 0.f) { SetFade(FadeTarget); }
}

void UBSOverlayWidget::ShowTitle(FName TitleKey, FName SubKey, float Seconds)
{
	TitleTotal = FMath::Max(Seconds, 1.f);
	SubTitleKey = SubKey;
	TitleLine.Show(TitleKey, TitleTotal);
	RefreshTexts();
}

void UBSOverlayWidget::RefreshTexts()
{
	if (!Title) { return; }
	Title->SetText(BSLoc::Text(TitleLine.Key));
	Sub->SetText(BSLoc::Text(SubTitleKey));
}

void UBSOverlayWidget::NativeTick(const FGeometry& Geometry, float DeltaTime)
{
	Super::NativeTick(Geometry, DeltaTime);
	if (!Black) { return; }
	// A long hitch right after loading must not swallow the fade.
	const float Step = FMath::Min(DeltaTime, 0.05f);
	if (Fade != FadeTarget)
	{
		Fade = FMath::FInterpConstantTo(Fade, FadeTarget, Step, FadeSpeed);
		Black->SetRenderOpacity(Fade);
	}
	const bool bWasVisible = TitleLine.Alpha > 0.f;
	if (TitleLine.Advance(Step, 1.4f) || bWasVisible)
	{
		Title->SetRenderOpacity(FMath::SmoothStep(0.f, 1.f, TitleLine.Alpha));
		Sub->SetRenderOpacity(FMath::SmoothStep(0.35f, 1.f, TitleLine.Alpha));
		const float Age = 1.f - TitleLine.Remaining / TitleTotal;
		Title->SetRenderScale(FVector2D(1.0 + 0.025 * Age)); // Barely noticeable push-in.
	}
}

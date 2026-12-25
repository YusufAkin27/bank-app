#include "UI/BSSettingsPage.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/ScrollBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Player/BSInputConfig.h"
#include "Player/BSPlayerController.h"
#include "UI/BSLocalization.h"
#include "UI/BSUISubsystem.h"

namespace
{
	const FName Sections[] = { TEXT("Set_Display"), TEXT("Set_Graphics"), TEXT("Set_Audio"), TEXT("Set_Access"), TEXT("Set_Controls"), TEXT("Set_Language") };
	const FName LevelKeys[] = { TEXT("Level_0"), TEXT("Level_1"), TEXT("Level_2"), TEXT("Level_3"), TEXT("Level_4") };
	const int32 FrameLimits[] = { 30, 60, 90, 120, 144, 165, 240, 0 };
	constexpr float RowSize = 19.f;

	FText OnOff(bool bValue) { return BSLoc::Text(bValue ? TEXT("Common_On") : TEXT("Common_Off")); }
	FText PercentText(float Value01) { return FText::FromString(FString::Printf(TEXT("%d"), FMath::RoundToInt32(Value01 * 100.f))); }
}

// ---- Frame ----------------------------------------------------------------------------------------------------

const FBSUserSettings& UBSSettingsPage::Current() const
{
	static const FBSUserSettings Defaults;
	const UBSSettingsSubsystem* Settings = Sub<UBSSettingsSubsystem>();
	return Settings ? Settings->Get() : Defaults;
}

void UBSSettingsPage::Edit(TFunctionRef<void(FBSUserSettings&)> Change)
{
	if (UBSSettingsSubsystem* Settings = Sub<UBSSettingsSubsystem>())
	{
		FBSUserSettings Next = Settings->Get();
		Change(Next);
		Settings->Set(Next);
		RefreshRows(); // A preset changes many rows at once, a single row changes the preset.
	}
}

void UBSSettingsPage::RefreshRows() { for (UBSMenuEntry* Entry : Entries) { if (Entry) { Entry->RefreshValue(); } } }

void UBSSettingsPage::BuildPage(UCanvasPanel* Canvas)
{
	AddHeader(Canvas, TEXT("Menu_Settings"));
	List = WidgetTree->ConstructWidget<UScrollBox>();
	List->SetScrollBarVisibility(ESlateVisibility::Collapsed);
	UCanvasPanelSlot* ListSlot = Canvas->AddChildToCanvas(List);
	ListSlot->SetAnchors(FAnchors(0.f, 0.f, 0.f, 1.f));
	ListSlot->SetOffsets(FMargin(120.f, 176.f, 860.f, 70.f));

	Description = BSUI::Text(WidgetTree, FText::GetEmpty(), EBSFont::Light, 15.f, BSUI::Dim, 10);
	Description->SetWrapTextAt(520.f);
	BSUI::Place(Canvas, Description, FVector2D(0.0, 0.0), FVector2D::ZeroVector, FVector2D(1080.0, 240.0));

	AddRow(TEXT("Set_Section"), [this]() { return BSLoc::Text(Sections[Section]); }, [this](int32 Direction) { SwitchSection(Direction); });
	switch (Section)
	{
	case 0: BuildDisplay(); break;
	case 1: BuildGraphics(); break;
	case 2: BuildAudio(); break;
	case 3: BuildAccessibility(); break;
	case 4: BuildControls(); break;
	default: BuildLanguage(); break;
	}
	AddButton(TEXT("Set_Defaults"), [this]()
	{
		if (Section == 4) { if (UBSInputConfig* Input = GetInput()) { Input->ResetToDefaults(); } }
		else if (UBSSettingsSubsystem* Settings = Sub<UBSSettingsSubsystem>()) { Settings->ResetToDefaults(); }
		RefreshRows();
	});
	ScrollWith(List, AddBackEntry(List));
}

void UBSSettingsPage::SwitchSection(int32 Direction)
{
	Section = BSLogic::CycleIndex(Section, Direction, UE_ARRAY_COUNT(Sections));
	bSeeWorld = Section == 0;
	Capturing = NAME_None;
	FocusIndex = 0;
	RequestRebuild();
}

void UBSSettingsPage::NativeDestruct()
{
	if (UBSSettingsSubsystem* Settings = Sub<UBSSettingsSubsystem>()) { Settings->Save(); }
	Super::NativeDestruct();
}

// ---- Rows -----------------------------------------------------------------------------------------------------

UBSMenuEntry* UBSSettingsPage::AddRow(FName Key, TFunction<FText()> Get, TFunction<void(int32)> Step, TFunction<float()> Fraction, bool bEnabled)
{
	UBSMenuEntry* Entry = AddEntry(List, BSLoc::Text(Key), RowSize, nullptr, bEnabled);
	Entry->SetupValue(MoveTemp(Get), MoveTemp(Step), MoveTemp(Fraction));
	ScrollWith(List, Entry);
	const FName DescKey(*(Key.ToString() + TEXT("_Desc")));
	Entry->OnHighlighted = [this, DescKey, Scroll = Entry->OnHighlighted]()
	{
		Scroll();
		Description->SetText(BSLoc::Has(DescKey) ? BSLoc::Text(DescKey) : FText::GetEmpty());
	};
	return Entry;
}

void UBSSettingsPage::AddToggle(FName Key, bool FBSUserSettings::* Member, bool bEnabled)
{
	AddRow(Key, [this, Member]() { return OnOff(Current().*Member); }, [this, Member](int32) { Edit([Member](FBSUserSettings& S) { S.*Member = !(S.*Member); }); }, nullptr, bEnabled);
}

void UBSSettingsPage::AddLevel(FName Key, int32 FBSUserSettings::* Member)
{
	AddRow(Key, [this, Member]() { return BSLoc::Text(LevelKeys[Current().*Member]); }, [this, Member](int32 Direction)
	{
		Edit([Member, Direction](FBSUserSettings& S) { S.*Member = BSLogic::CycleIndex(S.*Member, Direction, UE_ARRAY_COUNT(LevelKeys)); });
	});
}

void UBSSettingsPage::AddSlider(FName Key, TFunction<float&(FBSUserSettings&)> Access, float Min, float Max, float Step, bool bPercent)
{
	const auto Value = [this, Access]() { FBSUserSettings Copy = Current(); return Access(Copy); };
	AddRow(Key,
		[Value, bPercent]() { return bPercent ? PercentText(Value()) : FText::FromString(FString::SanitizeFloat(FMath::RoundToFloat(Value() * 100.f) / 100.f, 0)); },
		[this, Access, Min, Max, Step](int32 Direction) { Edit([&](FBSUserSettings& S) { float& V = Access(S); V = BSLogic::StepSetting(V, Direction, Min, Max, Step); }); },
		[Value, Min, Max]() { return (Value() - Min) / (Max - Min); });
}

void UBSSettingsPage::AddButton(FName Key, TFunction<void()> Action)
{
	UBSMenuEntry* Entry = AddEntry(List, BSLoc::Text(Key), 17.f, MoveTemp(Action));
	ScrollWith(List, Entry);
}

template <typename TEnum>
void UBSSettingsPage::AddChoice(FName Key, TEnum FBSUserSettings::* Member, TArray<FName> ValueKeys)
{
	const int32 Count = ValueKeys.Num();
	AddRow(Key, [this, Member, ValueKeys]() { return BSLoc::Text(ValueKeys[static_cast<int32>(Current().*Member)]); }, [this, Member, Count](int32 Direction)
	{
		Edit([Member, Direction, Count](FBSUserSettings& S) { S.*Member = static_cast<TEnum>(BSLogic::CycleIndex(static_cast<int32>(S.*Member), Direction, Count)); });
	});
}

// ---- Sections -------------------------------------------------------------------------------------------------

void UBSSettingsPage::BuildDisplay()
{
	UBSSettingsSubsystem* Settings = Sub<UBSSettingsSubsystem>();
	if (!Settings) { return; }
	Resolutions = Settings->GetSupportedResolutions();
	if (WantedWindowMode == INDEX_NONE)
	{
		WantedResolution = Settings->GetResolution();
		WantedWindowMode = Settings->GetWindowMode();
	}
	AddRow(TEXT("Set_Resolution"), [this]() { return FText::FromString(FString::Printf(TEXT("%d x %d"), WantedResolution.X, WantedResolution.Y)); }, [this](int32 Direction)
	{
		const int32 Index = FMath::Max(0, Resolutions.IndexOfByKey(WantedResolution));
		WantedResolution = Resolutions[BSLogic::CycleIndex(Index, Direction, Resolutions.Num())];
	});
	AddRow(TEXT("Set_WindowMode"), [this]() { return BSLoc::Text(FName(*FString::Printf(TEXT("Window_%d"), WantedWindowMode))); }, [this](int32 Direction)
	{
		WantedWindowMode = BSLogic::CycleIndex(WantedWindowMode, Direction, 3);
	});
	AddButton(TEXT("Set_ApplyVideo"), [this]()
	{
		UBSSettingsSubsystem* Target = Sub<UBSSettingsSubsystem>();
		UBSUISubsystem* UI = GetUI();
		if (!Target || !UI || (Target->GetResolution() == WantedResolution && Target->GetWindowMode() == WantedWindowMode)) { return; }
		Target->ApplyVideoMode(WantedResolution, WantedWindowMode);
		WantedWindowMode = INDEX_NONE; // Read again after the answer.
		if (UI->PushPage(UBSVideoConfirmPage::StaticClass())) { UI->ShowTop(); }
	});
	AddToggle(TEXT("Set_VSync"), &FBSUserSettings::bVSync);
	AddRow(TEXT("Set_FrameLimit"), [this]() { return Current().FrameLimit == 0 ? BSLoc::Text(TEXT("Common_Unlimited")) : FText::AsNumber(Current().FrameLimit); }, [this](int32 Direction)
	{
		Edit([Direction](FBSUserSettings& S)
		{
			const int32 Index = FMath::Max(0, MakeArrayView(FrameLimits).IndexOfByKey(S.FrameLimit));
			S.FrameLimit = FrameLimits[BSLogic::CycleIndex(Index, Direction, UE_ARRAY_COUNT(FrameLimits))];
		});
	});
	AddSlider(TEXT("Set_Brightness"), [](FBSUserSettings& S) -> float& { return S.Brightness; }, 0.7f, 1.5f, 0.05f, true);
	AddSlider(TEXT("Set_Gamma"), [](FBSUserSettings& S) -> float& { return S.Gamma; }, 1.6f, 2.8f, 0.1f, false);
	AddSlider(TEXT("Set_Fov"), [](FBSUserSettings& S) -> float& { return S.Fov; }, 65.f, 100.f, 1.f, false);
}

void UBSSettingsPage::BuildGraphics()
{
	AddRow(TEXT("Set_Preset"), [this]() { return BSLoc::Text(Current().Preset == EBSQualityPreset::Custom ? FName(TEXT("Level_Custom")) : LevelKeys[static_cast<int32>(Current().Preset)]); }, [this](int32 Direction)
	{
		const int32 Count = static_cast<int32>(EBSQualityPreset::Custom);
		const int32 Now = Current().Preset == EBSQualityPreset::Custom ? (Direction > 0 ? Count - 1 : 0) : static_cast<int32>(Current().Preset);
		if (UBSSettingsSubsystem* Settings = Sub<UBSSettingsSubsystem>()) { Settings->ApplyPreset(static_cast<EBSQualityPreset>(BSLogic::CycleIndex(Now, Direction, Count))); }
		RefreshRows();
	});
	AddLevel(TEXT("Set_ViewDistance"), &FBSUserSettings::ViewDistance);
	AddLevel(TEXT("Set_Textures"), &FBSUserSettings::Textures);
	AddLevel(TEXT("Set_Shadows"), &FBSUserSettings::Shadows);
	AddLevel(TEXT("Set_Reflections"), &FBSUserSettings::Reflections);
	AddLevel(TEXT("Set_GI"), &FBSUserSettings::GlobalIllumination);
	AddToggle(TEXT("Set_Lumen"), &FBSUserSettings::bLumen);
	if (UBSSettingsSubsystem::IsRayTracingSupported()) { AddToggle(TEXT("Set_RayTracing"), &FBSUserSettings::bRayTracing); }
	AddLevel(TEXT("Set_Effects"), &FBSUserSettings::Effects);
	AddLevel(TEXT("Set_Fog"), &FBSUserSettings::Fog);
	AddLevel(TEXT("Set_Foliage"), &FBSUserSettings::Foliage);
	AddLevel(TEXT("Set_AA"), &FBSUserSettings::AntiAliasing);
	AddRow(TEXT("Set_Upscaler"), [this]() { return BSLoc::Text(FName(*FString::Printf(TEXT("Upscaler_%d"), static_cast<int32>(Current().Upscaler)))); }, [this](int32 Direction)
	{
		// Vendor upscalers that are not in this build are skipped.
		Edit([Direction](FBSUserSettings& S) { S.Upscaler = static_cast<EBSUpscaler>(BSLogic::NextUpscaler(static_cast<BSLogic::Upscaler>(S.Upscaler), Direction, UBSSettingsSubsystem::GetUpscalerSupport())); });
	});
	if (UBSSettingsSubsystem::IsFrameGenerationSupported()) { AddToggle(TEXT("Set_FrameGen"), &FBSUserSettings::bFrameGeneration); }
	AddRow(TEXT("Set_RenderScale"), [this]() { return FText::FromString(FString::Printf(TEXT("%d"), Current().RenderScale)); }, [this](int32 Direction)
	{
		Edit([Direction](FBSUserSettings& S) { S.RenderScale = FMath::Clamp(S.RenderScale + Direction, 50, 100); });
	}, [this]() { return (Current().RenderScale - 50) / 50.f; });
	AddToggle(TEXT("Set_MotionBlur"), &FBSUserSettings::bMotionBlur);
	AddToggle(TEXT("Set_DOF"), &FBSUserSettings::bDepthOfField);
	AddSlider(TEXT("Set_Grain"), [](FBSUserSettings& S) -> float& { return S.FilmGrain; }, 0.f, 1.f, 0.1f, true);
	AddSlider(TEXT("Set_Chromatic"), [](FBSUserSettings& S) -> float& { return S.ChromaticAberration; }, 0.f, 1.f, 0.1f, true);
}

void UBSSettingsPage::BuildAudio()
{
	AddSlider(TEXT("Set_Master"), [](FBSUserSettings& S) -> float& { return S.MasterVolume; }, 0.f, 1.f, 0.05f, true);
	struct FBusRow { const TCHAR* Key; EBSSoundBus Bus; };
	static const FBusRow Buses[] = {
		{ TEXT("Set_Music"), EBSSoundBus::Music }, { TEXT("Set_Dialogue"), EBSSoundBus::Dialogue }, { TEXT("Set_Ambience"), EBSSoundBus::Ambience },
		{ TEXT("Set_EffectsVolume"), EBSSoundBus::Effects }, { TEXT("Set_UiVolume"), EBSSoundBus::UI } };
	for (const FBusRow& Row : Buses)
	{
		// Sanitise guarantees one entry per bus.
		AddSlider(Row.Key, [Index = static_cast<int32>(Row.Bus)](FBSUserSettings& S) -> float& { return S.Volumes[Index]; }, 0.f, 1.f, 0.05f, true);
	}
	AddChoice(TEXT("Set_DynamicRange"), &FBSUserSettings::DynamicRange, { TEXT("Range_0"), TEXT("Range_1"), TEXT("Range_2") });
}

void UBSSettingsPage::BuildAccessibility()
{
	AddToggle(TEXT("Set_Subtitles"), &FBSUserSettings::bSubtitles);
	AddSlider(TEXT("Set_SubtitleSize"), [](FBSUserSettings& S) -> float& { return S.SubtitleScale; }, 0.75f, 2.f, 0.25f, true);
	AddSlider(TEXT("Set_HeadBob"), [](FBSUserSettings& S) -> float& { return S.HeadBob; }, 0.f, 1.f, 0.1f, true);
	AddSlider(TEXT("Set_CameraShake"), [](FBSUserSettings& S) -> float& { return S.CameraShake; }, 0.f, 1.f, 0.1f, true);
	AddToggle(TEXT("Set_ReduceFlashes"), &FBSUserSettings::bReduceFlashes);
	AddToggle(TEXT("Set_MotionBlur"), &FBSUserSettings::bMotionBlur);
	AddChoice(TEXT("Set_ColorBlind"), &FBSUserSettings::ColorBlindMode, { TEXT("ColorBlind_0"), TEXT("ColorBlind_1"), TEXT("ColorBlind_2"), TEXT("ColorBlind_3") });
}

void UBSSettingsPage::BuildControls()
{
	AddSlider(TEXT("Set_MouseSens"), [](FBSUserSettings& S) -> float& { return S.MouseSensitivity; }, 0.1f, 3.f, 0.1f, false);
	AddSlider(TEXT("Set_PadSens"), [](FBSUserSettings& S) -> float& { return S.GamepadSensitivity; }, 0.1f, 3.f, 0.1f, false);
	AddToggle(TEXT("Set_InvertY"), &FBSUserSettings::bInvertY);
	AddToggle(TEXT("Set_Vibration"), &FBSUserSettings::bVibration);
	AddRow(TEXT("Set_Device"), [this]() { return BSLoc::Text(bGamepadKeys ? TEXT("Device_Pad") : TEXT("Device_Keyboard")); }, [this](int32)
	{
		bGamepadKeys = !bGamepadKeys;
		RequestRebuild();
	});

	const UBSInputConfig* Input = GetInput();
	if (!Input) { return; }
	for (const FName& Action : UBSInputConfig::RemappableActions())
	{
		// Movement has no gamepad button: it is the left stick.
		if (bGamepadKeys && !Input->GetKey(Action, true).IsValid()) { continue; }
		UBSMenuEntry* Entry = AddEntry(List, BSLoc::Text(FName(*(TEXT("Input_") + Action.ToString()))), RowSize, [this, Action]()
		{
			Capturing = Action;
			Description->SetText(BSLoc::Text(bGamepadKeys ? TEXT("Input_PressButton") : TEXT("Input_PressKey")));
			RefreshRows();
		});
		Entry->SetupValue([this, Action]()
		{
			const UBSInputConfig* Config = GetInput();
			return Capturing == Action ? FText::FromString(TEXT("...")) : Config ? KeyName(Config->GetKey(Action, bGamepadKeys)) : FText::GetEmpty();
		}, nullptr);
		ScrollWith(List, Entry);
	}
}

void UBSSettingsPage::BuildLanguage()
{
	AddRow(TEXT("Set_Language"), [this]() { return BSLoc::Text(Current().Language == TEXT("tr") ? TEXT("Language_tr") : TEXT("Language_en")); }, [this](int32)
	{
		Edit([](FBSUserSettings& S) { S.Language = S.Language == TEXT("tr") ? TEXT("en") : TEXT("tr"); });
	});
}

// ---- Key capture ----------------------------------------------------------------------------------------------

UBSInputConfig* UBSSettingsPage::GetInput() const
{
	const UBSUISubsystem* UI = GetUI();
	const ABSPlayerController* Controller = UI ? UI->GetPlayerController() : nullptr;
	return Controller ? Controller->GetInputConfig() : nullptr;
}

FText UBSSettingsPage::KeyName(const FKey& Key)
{
	if (!Key.IsValid()) { return FText::FromString(TEXT("\u2014")); }
	const FName Localised(*(TEXT("Key_") + Key.GetFName().ToString()));
	return BSLoc::Has(Localised) ? BSLoc::Text(Localised) : Key.GetDisplayName();
}

void UBSSettingsPage::FinishCapture(const FKey& Key)
{
	const FName Action = Capturing;
	Capturing = NAME_None;
	FText Conflict;
	UBSInputConfig* Input = GetInput();
	const bool bOk = Input && Input->Rebind(Action, Key, bGamepadKeys, Conflict);
	Description->SetText(bOk || Conflict.IsEmpty() ? FText::GetEmpty() : BSLoc::Format(TEXT("Input_Conflict"), { Conflict }));
	RefreshRows();
}

FReply UBSSettingsPage::NativeOnPreviewKeyDown(const FGeometry& Geometry, const FKeyEvent& Event)
{
	const FKey Key = Event.GetKey();
	if (!Capturing.IsNone())
	{
		if (Event.IsRepeat()) { return FReply::Handled(); }
		if (Key == EKeys::Escape)
		{
			Capturing = NAME_None;
			Description->SetText(FText::GetEmpty());
			RefreshRows();
		}
		else if (Key.IsGamepadKey() == bGamepadKeys) { FinishCapture(Key); }
		return FReply::Handled();
	}
	if (!Event.IsRepeat())
	{
		if (Key == EKeys::Q || Key == EKeys::Gamepad_LeftShoulder) { SwitchSection(-1); return FReply::Handled(); }
		if (Key == EKeys::E || Key == EKeys::Gamepad_RightShoulder) { SwitchSection(1); return FReply::Handled(); }
	}
	return Super::NativeOnPreviewKeyDown(Geometry, Event);
}

FReply UBSSettingsPage::NativeOnPreviewMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event)
{
	if (!Capturing.IsNone())
	{
		if (!bGamepadKeys) { FinishCapture(Event.GetEffectingButton()); }
		return FReply::Handled();
	}
	return Super::NativeOnPreviewMouseButtonDown(Geometry, Event);
}

// ---- Video confirmation ---------------------------------------------------------------------------------------

void UBSVideoConfirmPage::BuildPage(UCanvasPanel* Canvas)
{
	const FVector2D Middle(0.5, 0.5);
	BSUI::Place(Canvas, BSUI::Text(WidgetTree, BSLoc::Text(TEXT("Confirm_Video")), EBSFont::Light, 23.f, BSUI::Cream, 40), Middle, FVector2D(0.5, 1.0), FVector2D(0.0, -80.0));
	Countdown = BSUI::Text(WidgetTree, FText::GetEmpty(), EBSFont::Light, 19.f, BSUI::Dim);
	BSUI::Place(Canvas, Countdown, Middle, FVector2D(0.5, 1.0), FVector2D(0.0, -36.0));
	UVerticalBox* Box = WidgetTree->ConstructWidget<UVerticalBox>();
	BSUI::Place(Canvas, Box, Middle, FVector2D(0.5, 0.0), FVector2D::ZeroVector, FVector2D(220.0, 130.0));
	AddEntry(Box, BSLoc::Text(TEXT("Video_Keep")), 21.f, [this]()
	{
		if (bDecided) { return; }
		bDecided = true;
		if (UBSSettingsSubsystem* Settings = Sub<UBSSettingsSubsystem>()) { Settings->ConfirmVideoMode(); }
		if (UBSUISubsystem* UI = GetUI()) { UI->PopPage(); }
	});
	AddEntry(Box, BSLoc::Text(TEXT("Video_Revert")), 21.f, [this]() { HandleBack(); });
	FocusIndex = 1;
}

void UBSVideoConfirmPage::HandleBack()
{
	if (bDecided) { return; }
	bDecided = true;
	if (UBSSettingsSubsystem* Settings = Sub<UBSSettingsSubsystem>()) { Settings->RevertVideoMode(); }
	Super::HandleBack();
}

void UBSVideoConfirmPage::NativeTick(const FGeometry& Geometry, float DeltaTime)
{
	Super::NativeTick(Geometry, DeltaTime);
	if (bDecided || !Countdown) { return; }
	Remaining -= DeltaTime;
	Countdown->SetText(FText::AsNumber(FMath::Max(0, FMath::CeilToInt32(Remaining))));
	if (Remaining <= 0.f) { HandleBack(); }
}

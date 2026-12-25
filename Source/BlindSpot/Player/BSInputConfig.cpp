#include "Player/BSInputConfig.h"

#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "UI/BSLocalization.h"

namespace BSBindings
{
	struct FActionDefault
	{
		FName Name;
		FKey Keyboard;
		FKey Gamepad;
		/** Second keyboard key; dropped while another action uses it. */
		FKey Alternate;
	};

	const TArray<FActionDefault>& GetDefaults()
	{
		static const TArray<FActionDefault> Defaults = {
			{ BSInput::MoveForward, EKeys::W, EKeys::Invalid, EKeys::Up },
			{ BSInput::MoveBack, EKeys::S, EKeys::Invalid, EKeys::Down },
			{ BSInput::MoveLeft, EKeys::A, EKeys::Invalid, EKeys::Left },
			{ BSInput::MoveRight, EKeys::D, EKeys::Invalid, EKeys::Right },
			{ BSInput::Run, EKeys::LeftShift, EKeys::Gamepad_LeftThumbstick, EKeys::Invalid },
			{ BSInput::Crouch, EKeys::LeftControl, EKeys::Gamepad_FaceButton_Right, EKeys::C },
			{ BSInput::Interact, EKeys::E, EKeys::Gamepad_FaceButton_Bottom, EKeys::Invalid },
			{ BSInput::Flashlight, EKeys::F, EKeys::Gamepad_FaceButton_Top, EKeys::Invalid },
			{ BSInput::Battery, EKeys::R, EKeys::Gamepad_FaceButton_Left, EKeys::Invalid },
			{ BSInput::Inventory, EKeys::Tab, EKeys::Gamepad_DPad_Up, EKeys::Invalid },
			{ BSInput::Journal, EKeys::J, EKeys::Gamepad_DPad_Left, EKeys::Invalid },
			{ BSInput::Map, EKeys::M, EKeys::Gamepad_DPad_Right, EKeys::Invalid },
			{ BSInput::LeanLeft, EKeys::Q, EKeys::Gamepad_LeftShoulder, EKeys::Invalid },
			{ BSInput::Focus, EKeys::RightMouseButton, EKeys::Gamepad_LeftTrigger, EKeys::Invalid },
			{ BSInput::Use, EKeys::LeftMouseButton, EKeys::Gamepad_RightTrigger, EKeys::Invalid }
		};
		return Defaults;
	}

	const FActionDefault* FindDefault(FName Action)
	{
		return GetDefaults().FindByPredicate([Action](const FActionDefault& D) { return D.Name == Action; });
	}

	bool IsReserved(const FKey& Key)
	{
		return Key == EKeys::Escape || Key == EKeys::Gamepad_Special_Right || Key == EKeys::Tilde
			|| Key == EKeys::LeftCommand || Key == EKeys::RightCommand;
	}

	bool IsBindable(const FKey& Key, bool bGamepad)
	{
		return Key.IsValid() && Key.IsGamepadKey() == bGamepad && Key.IsBindableToActions()
			&& !Key.IsAxis1D() && !Key.IsAxis2D() && !Key.IsAxis3D() && !Key.IsTouch() && !IsReserved(Key);
	}
}

const TArray<FName>& UBSInputConfig::RemappableActions()
{
	static const TArray<FName> Names = []
	{
		TArray<FName> Out;
		for (const BSBindings::FActionDefault& Default : BSBindings::GetDefaults()) { Out.Add(Default.Name); }
		return Out;
	}();
	return Names;
}

UInputAction* UBSInputConfig::CreateAction(FName Name, bool bAxis2D, bool bWhenPaused)
{
	UInputAction* Action = NewObject<UInputAction>(this, FName(*(TEXT("IA_") + Name.ToString())), RF_Transient);
	Action->ValueType = bAxis2D ? EInputActionValueType::Axis2D : EInputActionValueType::Boolean;
	Action->bTriggerWhenPaused = bWhenPaused;
	Action->bConsumeInput = true;
	Actions.Add(Name, Action);
	return Action;
}

void UBSInputConfig::Initialize()
{
	if (Context) { return; }

	CreateAction(BSInput::Move, true, false);
	CreateAction(BSInput::Look, true, false);
	CreateAction(BSInput::LookStick, true, false);
	CreateAction(BSInput::Pause, false, true);
	for (const FName Name : { BSInput::Run, BSInput::Crouch, BSInput::Interact, BSInput::Flashlight, BSInput::Battery,
		BSInput::LeanLeft, BSInput::Focus, BSInput::Use })
	{
		CreateAction(Name, false, false);
	}
	// These also close their screen, which may have paused the game.
	for (const FName Name : { BSInput::Inventory, BSInput::Journal, BSInput::Map })
	{
		CreateAction(Name, false, true);
	}
	Context = NewObject<UInputMappingContext>(this, TEXT("IMC_BlindSpot"), RF_Transient);

	for (const BSBindings::FActionDefault& Default : BSBindings::GetDefaults())
	{
		KeyboardKeys.Add(Default.Name, Default.Keyboard);
		GamepadKeys.Add(Default.Name, Default.Gamepad);
	}

	// The class default object only holds what was on disk at startup; read the current values.
	LoadConfig();
	for (const FBSKeyBinding& Saved : CustomBindings)
	{
		const FKey Key(Saved.Key);
		if (BSBindings::FindDefault(Saved.Action) && BSBindings::IsBindable(Key, Saved.bGamepad))
		{
			(Saved.bGamepad ? GamepadKeys : KeyboardKeys).Add(Saved.Action, Key);
		}
	}
	RebuildContext();
}

UInputAction* UBSInputConfig::GetAction(FName Action) const
{
	const TObjectPtr<UInputAction>* Found = Actions.Find(Action);
	return Found ? Found->Get() : nullptr;
}

FKey UBSInputConfig::GetKey(FName Action, bool bGamepad) const
{
	if (Action == BSInput::Pause) { return bGamepad ? EKeys::Gamepad_Special_Right : EKeys::Escape; }
	const FKey* Key = (bGamepad ? GamepadKeys : KeyboardKeys).Find(Action);
	return Key ? *Key : EKeys::Invalid;
}

FName UBSInputConfig::FindActionUsing(FKey Key, bool bGamepad, FName Except) const
{
	for (const TPair<FName, FKey>& Pair : bGamepad ? GamepadKeys : KeyboardKeys)
	{
		if (Pair.Key != Except && Pair.Value == Key) { return Pair.Key; }
	}
	return NAME_None;
}

bool UBSInputConfig::Rebind(FName Action, FKey Key, bool bGamepad, FText& OutConflict)
{
	OutConflict = FText::GetEmpty();
	const BSBindings::FActionDefault* Default = BSBindings::FindDefault(Action);
	if (!Default || (bGamepad && !Default->Gamepad.IsValid()) || !BSBindings::IsBindable(Key, bGamepad))
	{
		OutConflict = BSLoc::Text(TEXT("Input_KeyNotAllowed"));
		return false;
	}
	const FName Other = FindActionUsing(Key, bGamepad, Action);
	if (!Other.IsNone())
	{
		OutConflict = BSLoc::Text(FName(*(TEXT("Input_") + Other.ToString())));
		return false;
	}
	(bGamepad ? GamepadKeys : KeyboardKeys).Add(Action, Key);
	StoreBindings();
	RebuildContext();
	return true;
}

void UBSInputConfig::ResetToDefaults()
{
	for (const BSBindings::FActionDefault& Default : BSBindings::GetDefaults())
	{
		KeyboardKeys.Add(Default.Name, Default.Keyboard);
		GamepadKeys.Add(Default.Name, Default.Gamepad);
	}
	StoreBindings();
	RebuildContext();
}

void UBSInputConfig::StoreBindings()
{
	CustomBindings.Reset();
	for (const BSBindings::FActionDefault& Default : BSBindings::GetDefaults())
	{
		const FKey Keyboard = GetKey(Default.Name, false);
		const FKey Gamepad = GetKey(Default.Name, true);
		if (Keyboard != Default.Keyboard) { CustomBindings.Add({ Default.Name, Keyboard.GetFName(), false }); }
		if (Gamepad != Default.Gamepad) { CustomBindings.Add({ Default.Name, Gamepad.GetFName(), true }); }
	}
	SaveConfig();
}

void UBSInputConfig::RebuildContext()
{
	Context->UnmapAll();

	const auto MapKeyTo = [this](FName ActionName, FKey Key, bool bSwizzle, bool bNegate)
	{
		if (!Key.IsValid()) { return; }
		FEnhancedActionKeyMapping& Mapping = Context->MapKey(GetAction(ActionName), Key);
		if (bSwizzle) { Mapping.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(Context)); }   // default order YXZ: X key -> Y value
		if (bNegate) { Mapping.Modifiers.Add(NewObject<UInputModifierNegate>(Context)); }
	};

	const auto MapMove = [&](FName Direction, bool bSwizzle, bool bNegate)
	{
		MapKeyTo(BSInput::Move, GetKey(Direction, false), bSwizzle, bNegate);
		const FKey Alternate = BSBindings::FindDefault(Direction)->Alternate;
		if (FindActionUsing(Alternate, false, NAME_None).IsNone())
		{
			MapKeyTo(BSInput::Move, Alternate, bSwizzle, bNegate);
		}
	};
	MapMove(BSInput::MoveForward, true, false);
	MapMove(BSInput::MoveBack, true, true);
	MapMove(BSInput::MoveLeft, false, true);
	MapMove(BSInput::MoveRight, false, false);

	const auto MapStick = [this](FName ActionName, FKey Stick)
	{
		FEnhancedActionKeyMapping& Mapping = Context->MapKey(GetAction(ActionName), Stick);
		UInputModifierDeadZone* DeadZone = NewObject<UInputModifierDeadZone>(Context);
		DeadZone->LowerThreshold = 0.18f;
		DeadZone->UpperThreshold = 0.95f;
		DeadZone->Type = EDeadZoneType::Radial;
		Mapping.Modifiers.Add(DeadZone);
	};
	MapStick(BSInput::Move, EKeys::Gamepad_Left2D);
	MapStick(BSInput::LookStick, EKeys::Gamepad_Right2D);
	MapKeyTo(BSInput::Look, EKeys::Mouse2D, false, false);
	MapKeyTo(BSInput::Pause, EKeys::Escape, false, false);
	MapKeyTo(BSInput::Pause, EKeys::Gamepad_Special_Right, false, false);

	for (const BSBindings::FActionDefault& Default : BSBindings::GetDefaults())
	{
		if (!Actions.Contains(Default.Name)) { continue; }   // the four move directions feed Move
		MapKeyTo(Default.Name, GetKey(Default.Name, false), false, false);
		MapKeyTo(Default.Name, GetKey(Default.Name, true), false, false);
		if (Default.Alternate.IsValid() && FindActionUsing(Default.Alternate, false, NAME_None).IsNone())
		{
			MapKeyTo(Default.Name, Default.Alternate, false, false);
		}
	}
	OnBindingsChanged.Broadcast();
}

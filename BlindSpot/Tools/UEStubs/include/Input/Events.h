// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "InputCoreTypes.h"
#include "Types/SlateEnums.h"
#include "Types/SlateVector2.h"
#include "Layout/Geometry.h"
struct FFocusEvent { static UScriptStruct* StaticStruct(); EFocusCause GetCause() const; uint32 GetUser() const; };
struct FInputEvent { static UScriptStruct* StaticStruct(); virtual ~FInputEvent(); bool IsRepeat() const; bool IsShiftDown() const; bool IsControlDown() const; bool IsAltDown() const; uint32 GetUserIndex() const; };
struct FKeyEvent : FInputEvent { FKey GetKey() const; uint32 GetCharacter() const; }; struct FAnalogInputEvent : FKeyEvent { float GetAnalogValue() const; };
struct FPointerEvent : FInputEvent { UE::Slate::FDeprecateVector2DResult GetScreenSpacePosition() const; UE::Slate::FDeprecateVector2DResult GetLastScreenSpacePosition() const; UE::Slate::FDeprecateVector2DResult GetCursorDelta() const; bool IsMouseButtonDown(FKey) const; FKey GetEffectingButton() const; float GetWheelDelta() const; bool IsTouchEvent() const; };
struct FCharacterEvent : FInputEvent { TCHAR GetCharacter() const; }; struct FNavigationEvent : FInputEvent { EUINavigation GetNavigationType() const; ENavigationGenesis GetNavigationGenesis() const; };

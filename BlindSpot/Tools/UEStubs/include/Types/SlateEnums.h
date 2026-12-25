// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
enum class EFocusCause : uint8 { Mouse, Navigation, SetDirectly, Cleared, OtherWidgetLostFocus, WindowActivate };
enum class EUINavigation : uint8 { Left, Right, Up, Down, Next, Previous, Num, Invalid }; enum class EUINavigationAction : uint8 { Accept, Back, Num, Invalid };
enum class ENavigationGenesis : uint8 { Keyboard, Controller, User };
enum class EConsumeMouseWheel : uint8 { WhenScrollingPossible, Always, Never };
enum EHorizontalAlignment : int { HAlign_Fill, HAlign_Left, HAlign_Center, HAlign_Right }; enum EVerticalAlignment : int { VAlign_Fill, VAlign_Top, VAlign_Center, VAlign_Bottom };
enum EOrientation : int { Orient_Horizontal, Orient_Vertical };
namespace ETextJustify { enum Type : int { Left, Center, Right, InvariantLeft, InvariantRight }; }

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Types/SlateEnums.h"
enum class ESlateVisibility : uint8 { Visible, Collapsed, Hidden, HitTestInvisible, SelfHitTestInvisible }; namespace ESlateSizeRule { enum Type : int { Automatic, Fill }; }
struct FSlateChildSize { float Value; TEnumAsByte<ESlateSizeRule::Type> SizeRule; FSlateChildSize(); FSlateChildSize(ESlateSizeRule::Type); };

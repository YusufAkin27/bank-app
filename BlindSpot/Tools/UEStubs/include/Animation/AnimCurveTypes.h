// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
struct FBlendedCurve { void InitFrom(const FBlendedCurve&); void CopyFrom(const FBlendedCurve&); };
namespace UE::Anim { struct FStackAttributeContainer { void CopyFrom(const FStackAttributeContainer&); }; }

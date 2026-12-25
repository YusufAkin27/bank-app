// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
namespace UE::Slate
{
	struct FDeprecateVector2DResult : FVector2f { using FVector2f::FVector2f; FDeprecateVector2DResult() {} FDeprecateVector2DResult(const FVector2f& V) : FVector2f(V) {} FDeprecateVector2DResult& operator=(const FVector2D&) { return *this; } FDeprecateVector2DResult& operator=(const FVector2f&) { return *this; } operator FVector2D() const { return FVector2D(X, Y); } };
	struct FDeprecateVector2DParameter : FVector2f { FDeprecateVector2DParameter() {} FDeprecateVector2DParameter(const FVector2f& V) : FVector2f(V) {} FDeprecateVector2DParameter(const FVector2D& V) : FVector2f((float)V.X, (float)V.Y) {} FDeprecateVector2DParameter(const FDeprecateVector2DResult& V) : FVector2f(V) {} FDeprecateVector2DParameter(float InX, float InY) : FVector2f(InX, InY) {} };
}
using FDeprecateSlateVector2D = UE::Slate::FDeprecateVector2DResult;

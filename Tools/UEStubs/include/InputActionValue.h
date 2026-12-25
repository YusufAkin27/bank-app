// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
enum class EInputActionValueType : uint8 { Boolean, Axis1D, Axis2D, Axis3D };
struct FInputActionValue { static UScriptStruct* StaticStruct(); FInputActionValue(); explicit FInputActionValue(bool); template<class T> T Get() const { static_assert(std::is_same_v<T, bool> || std::is_same_v<T, float> || std::is_same_v<T, FVector2D> || std::is_same_v<T, FVector>); return T(); } float GetMagnitude() const; bool IsNonZero(float = 1.e-4f) const; EInputActionValueType GetValueType() const; };

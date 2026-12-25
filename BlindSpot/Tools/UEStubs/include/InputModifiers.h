// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "InputActionValue.h"
enum class EDeadZoneType : uint8 { Axial, Radial, UnscaledRadial }; enum class EInputAxisSwizzle : uint8 { YXZ, ZYX, XZY, YZX, ZXY };
class UInputModifier : public UObject { UE_STUB_CLASS(UInputModifier, UObject) };
class UInputModifierDeadZone : public UInputModifier { UE_STUB_CLASS(UInputModifierDeadZone, UInputModifier) float LowerThreshold; float UpperThreshold; EDeadZoneType Type; };
class UInputModifierNegate : public UInputModifier { UE_STUB_CLASS(UInputModifierNegate, UInputModifier) bool bX; bool bY; bool bZ; };
class UInputModifierSwizzleAxis : public UInputModifier { UE_STUB_CLASS(UInputModifierSwizzleAxis, UInputModifier) EInputAxisSwizzle Order; };
class UInputModifierScalar : public UInputModifier { UE_STUB_CLASS(UInputModifierScalar, UInputModifier) FVector Scalar; };

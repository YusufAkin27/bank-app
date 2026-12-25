// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/ShapeComponent.h"
class UCapsuleComponent : public UShapeComponent { UE_STUB_CLASS(UCapsuleComponent, UShapeComponent) void InitCapsuleSize(float, float); void SetCapsuleSize(float, float, bool = true); void SetCapsuleHalfHeight(float, bool = true); void SetCapsuleRadius(float, bool = true); float GetScaledCapsuleRadius() const; float GetScaledCapsuleHalfHeight() const; float GetUnscaledCapsuleRadius() const; float GetUnscaledCapsuleHalfHeight() const; void GetScaledCapsuleSize(float&, float&) const; protected: float CapsuleHalfHeight; float CapsuleRadius; };

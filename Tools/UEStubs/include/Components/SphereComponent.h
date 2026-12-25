// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/ShapeComponent.h"
class USphereComponent : public UShapeComponent { UE_STUB_CLASS(USphereComponent, UShapeComponent) void SetSphereRadius(float, bool = true); void InitSphereRadius(float); float GetScaledSphereRadius() const; float GetUnscaledSphereRadius() const; protected: float SphereRadius; };

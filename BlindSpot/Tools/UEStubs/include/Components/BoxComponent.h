// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/ShapeComponent.h"
class UBoxComponent : public UShapeComponent { UE_STUB_CLASS(UBoxComponent, UShapeComponent) void SetBoxExtent(FVector, bool bUpdateOverlaps = true); void InitBoxExtent(FVector); FVector GetScaledBoxExtent() const; FVector GetUnscaledBoxExtent() const; protected: FVector BoxExtent; };

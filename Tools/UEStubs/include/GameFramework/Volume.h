// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "GameFramework/Actor.h"
class ABrush : public AActor { UE_STUB_CLASS(ABrush, AActor) }; class AVolume : public ABrush { UE_STUB_CLASS(AVolume, ABrush) bool EncompassesPoint(FVector, float = 0.f, float* = nullptr) const; FBoxSphereBounds GetBounds() const; };

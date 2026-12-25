// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/PrimitiveComponent.h"
class UNavAreaBase;
class UShapeComponent : public UPrimitiveComponent { UE_STUB_CLASS(UShapeComponent, UPrimitiveComponent) FColor ShapeColor; uint8 bDrawOnlyIfSelected : 1; uint8 bShouldCollideWhenPlacing : 1; uint8 bDynamicObstacle : 1; void SetAreaClassOverride(TSubclassOf<UNavAreaBase>); void SetUseSystemDefaultObstacleAreaClass(); void SetLineThickness(float); virtual void UpdateBodySetup(); };

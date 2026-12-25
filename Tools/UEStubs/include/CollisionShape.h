// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
struct FCollisionShape { static FCollisionShape MakeBox(const FVector&); static FCollisionShape MakeBox(const FVector3f&); static FCollisionShape MakeSphere(const float); static FCollisionShape MakeCapsule(const float, const float); static FCollisionShape MakeCapsule(const FVector&); FVector GetExtent() const; bool IsNearlyZero() const; };

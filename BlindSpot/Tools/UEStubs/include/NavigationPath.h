// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "NavigationData.h"
class UNavigationPath : public UObject { UE_STUB_CLASS(UNavigationPath, UObject) TArray<FVector> PathPoints; bool IsPartial() const; bool IsValid() const; double GetPathLength() const; double GetPathCost() const; };

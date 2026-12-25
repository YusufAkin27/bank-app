// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Math/UnrealMathUtility.h"
struct FRandomStream { FRandomStream(); FRandomStream(int32); void Initialize(int32); void GenerateNewSeed(); float FRand() const; float GetFraction() const; float FRandRange(float, float) const; int32 RandRange(int32, int32) const; int32 RandHelper(int32) const; FVector VRand() const; FVector GetUnitVector() const; int32 GetInitialSeed() const; };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "Animation/AnimTypes.h"
class USkeleton;
struct FDeltaTimeRecord { float Delta; FDeltaTimeRecord(); explicit FDeltaTimeRecord(float); void Set(float InPrevious, float InDelta); void SetPrevious(float); float GetPrevious() const; bool IsPreviousValid() const; };
struct FAnimExtractContext { bool bExtractRootMotion; double CurrentTime; FDeltaTimeRecord DeltaTimeRecord; bool bLooping; FAnimExtractContext(); FAnimExtractContext(double InCurrentTime, bool InExtractRootMotion = false, FDeltaTimeRecord InDeltaTimeRecord = {}, bool InLooping = false); };
class UAnimationAsset : public UObject { UE_STUB_CLASS(UAnimationAsset, UObject) USkeleton* GetSkeleton() const; virtual float GetPlayLength() const; };

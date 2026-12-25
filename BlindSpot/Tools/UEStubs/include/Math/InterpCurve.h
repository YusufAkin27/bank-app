// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Math/InterpCurvePoint.h"
template<class T> class FInterpCurve { public: TArray<FInterpCurvePoint<T>> Points; bool bIsLooped = false; float LoopKeyOffset = 0.f; FInterpCurve() = default; int32 AddPoint(const float InVal, const T& OutVal); void Reset(); T Eval(const float InVal, const T& Default = T(ForceInit)) const; T EvalDerivative(const float InVal, const T& Default = T(ForceInit)) const; float FindNearest(const T&, float&) const; void AutoSetTangents(float Tension = 0.0f, bool bStationaryEndpoints = true); void SetLoopKey(float); void ClearLoopKey(); };
typedef FInterpCurve<float> FInterpCurveFloatStub;
#define UE_STUB_CURVE(N, T) struct N : FInterpCurve<T> {};
UE_STUB_CURVE(FInterpCurveVector, FVector) UE_STUB_CURVE(FInterpCurveQuat, FQuat) UE_STUB_CURVE(FInterpCurveVector2D, FVector2D)

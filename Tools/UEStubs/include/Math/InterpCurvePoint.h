// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Math/UnrealMathUtility.h"
enum EInterpCurveMode : int { CIM_Linear, CIM_CurveAuto, CIM_Constant, CIM_CurveUser, CIM_CurveBreak, CIM_CurveAutoClamped, CIM_Unknown };
template<class T> class FInterpCurvePoint { public: float InVal; T OutVal; T ArriveTangent; T LeaveTangent; TEnumAsByte<EInterpCurveMode> InterpMode; FInterpCurvePoint(); FInterpCurvePoint(const float, const T&); FInterpCurvePoint(const float, const T&, const T&, const T&, const EInterpCurveMode); };
typedef FInterpCurvePoint<FVector> FInterpCurvePointVector;

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreTypes.h"
#include "Math/Vector.h"
#define UE_PI (3.1415926535897932f)
#define UE_TWO_PI (6.2831853071795865f)
#define UE_HALF_PI (1.57079632679f)
#define UE_INV_PI (0.31830988618f)
#define UE_DOUBLE_PI (3.141592653589793238462643383279502884197169399)
#define UE_DOUBLE_TWO_PI (6.283185307179586476925286766559005768394338798750)
#define UE_DOUBLE_HALF_PI (1.57079632679489661923)
#define UE_SMALL_NUMBER (1.e-8f)
#define UE_KINDA_SMALL_NUMBER (1.e-4f)
#define UE_BIG_NUMBER (3.4e+38f)
#define UE_EULERS_NUMBER (2.71828182845904523536f)
#define PI UE_PI
#define SMALL_NUMBER UE_SMALL_NUMBER
#define KINDA_SMALL_NUMBER UE_KINDA_SMALL_NUMBER
#define BIG_NUMBER UE_BIG_NUMBER
namespace UEStub { template<class A, class B> concept CMixFloat = !std::is_same_v<A, B> && std::is_floating_point_v<A> && std::is_floating_point_v<B>; template<class T> concept CFloat = std::is_floating_point_v<T>; template<class T> concept CInt = std::is_integral_v<T>; template<class A, class B, class C> concept CMix3 = CFloat<A> && CFloat<B> && CFloat<C> && (!std::is_same_v<A, B> || !std::is_same_v<B, C>); }
#define UE_STUB_F1(N) static float N(float); static double N(double); template<UEStub::CInt T> static double N(T V) { return N(double(V)); }
#define UE_STUB_F2(N) static float N(float, float); static double N(double, double); template<class A, class B> requires UEStub::CMixFloat<A, B> static double N(A X, B Y) { return N(double(X), double(Y)); }
struct FMath
{
	UE_STUB_F1(Sin) UE_STUB_F1(Cos) UE_STUB_F1(Tan) UE_STUB_F1(Asin) UE_STUB_F1(Acos) UE_STUB_F1(Atan) UE_STUB_F1(Exp) UE_STUB_F1(Loge) UE_STUB_F1(Log2) UE_STUB_F1(Sqrt) UE_STUB_F1(InvSqrt) UE_STUB_F1(Frac) UE_STUB_F1(Fractional) UE_STUB_F1(Exp2) UE_STUB_F1(Sinh)
	UE_STUB_F2(Atan2) UE_STUB_F2(Fmod) UE_STUB_F2(Pow) UE_STUB_F2(FRandRange)
	static void SinCos(float*, float*, float); static void SinCos(double*, double*, double);
	static int32 TruncToInt(float); static int64 TruncToInt(double); static int32 TruncToInt32(float); static int32 TruncToInt32(double); static float TruncToFloat(float); static double TruncToDouble(double);
	static int32 FloorToInt(float); static int64 FloorToInt(double); static int32 FloorToInt32(float); static int32 FloorToInt32(double); static float FloorToFloat(float); static double FloorToFloat(double); static double FloorToDouble(double);
	static int32 RoundToInt(float); static int64 RoundToInt(double); static int32 RoundToInt32(float); static int32 RoundToInt32(double); static float RoundToFloat(float); static double RoundToFloat(double); static double RoundToDouble(double);
	static int32 CeilToInt(float); static int64 CeilToInt(double); static int32 CeilToInt32(float); static int32 CeilToInt32(double); static float CeilToFloat(float); static double CeilToFloat(double); static double CeilToDouble(double);
	static int32 Rand(); static int32 Rand32(); static float FRand(); static bool RandBool(); static int32 RandHelper(int32);
	static int32 RandRange(int32, int32); static int64 RandRange(int64, int64); static float RandRange(float, float); static double RandRange(double, double);
	static FVector VRand(); static FVector VRandCone(const FVector&, float); static FVector RandPointInBox(const FBox&); static FVector2D RandPointInCircle(float); static FVector GetReflectionVector(const FVector&, const FVector&);
	template<class T> static constexpr T Abs(const T A) { return A < T(0) ? -A : A; }
	template<class T> static constexpr T Sign(const T A) { return A > T(0) ? T(1) : (A < T(0) ? T(-1) : T(0)); }
	template<class T> static constexpr T Max(const T A, const T B) { return B < A ? A : B; } template<class T> static constexpr T Min(const T A, const T B) { return A < B ? A : B; }
	template<class A, class B> requires UEStub::CMixFloat<A, B> static constexpr double Max(A X, B Y) { return Max<double>(X, Y); } template<class A, class B> requires UEStub::CMixFloat<A, B> static constexpr double Min(A X, B Y) { return Min<double>(X, Y); }
	template<class T> static constexpr T Max3(const T A, const T B, const T C) { return Max(A, Max(B, C)); } template<class T> static constexpr T Min3(const T A, const T B, const T C) { return Min(A, Min(B, C)); }
	template<class T> static constexpr T Square(const T A) { return A * A; } template<class T> static constexpr T Cube(const T A) { return A * A * A; }
	template<class T> static constexpr T Clamp(const T X, const T Lo, const T Hi) { return X < Lo ? Lo : (X < Hi ? X : Hi); } template<class A, class B, class C> requires UEStub::CMix3<A, B, C> static constexpr double Clamp(A X, B Lo, C Hi) { return Clamp<double>(X, Lo, Hi); }
	template<class T> static constexpr T Wrap(const T X, const T Lo, const T Hi) { return X; }
	template<class T> static constexpr T DivideAndRoundUp(T A, T B) { return A / B; }
	template<class T, class U> static T Lerp(const T& A, const T& B, const U& Alpha) { return T(A + Alpha * (B - A)); }
	template<class T1, class T2, class T3> requires (!std::is_same_v<T1, T2>) static auto Lerp(const T1& A, const T2& B, const T3& Alpha) -> decltype(A * B) { using X = decltype(A * B); return Lerp(X(A), X(B), Alpha); }
	template<class U> static FRotator Lerp(const FRotator& A, const FRotator& B, const U& Alpha); template<class U> static FQuat Lerp(const FQuat& A, const FQuat& B, const U& Alpha);
	template<class T> static T InterpEaseIn(const T& A, const T& B, float Alpha, float Exp) { return Lerp(A, B, Alpha); } template<class T> static T InterpEaseOut(const T& A, const T& B, float Alpha, float Exp) { return Lerp(A, B, Alpha); } template<class T> static T InterpEaseInOut(const T& A, const T& B, float Alpha, float Exp) { return Lerp(A, B, Alpha); } template<class T> static T InterpSinInOut(const T& A, const T& B, float Alpha) { return Lerp(A, B, Alpha); }
	template<UEStub::CFloat T> static T SmoothStep(T A, T B, T X) { return X; }
	static bool IsNearlyEqual(float, float, float = UE_SMALL_NUMBER); static bool IsNearlyEqual(double, double, double = UE_SMALL_NUMBER); static bool IsNearlyZero(float, float = UE_SMALL_NUMBER); static bool IsNearlyZero(double, double = UE_SMALL_NUMBER);
	static bool IsFinite(float); static bool IsFinite(double); static bool IsNaN(float); static bool IsNaN(double);
	template<class A, class B, class C, class D> requires (std::is_arithmetic_v<A> && std::is_arithmetic_v<B>) static auto FInterpTo(A Cur, B Target, C Dt, D Speed) -> decltype(A() * B() * C() * D()) { return {}; } template<class A, class B, class C, class D> requires (std::is_arithmetic_v<A> && std::is_arithmetic_v<B>) static auto FInterpConstantTo(A Cur, B Target, C Dt, D Speed) -> decltype(A() * B() * C() * D()) { return {}; }
	static FVector VInterpTo(const FVector&, const FVector&, float, float); static FVector VInterpConstantTo(const FVector&, const FVector&, float, float); static FVector2D Vector2DInterpTo(const FVector2D&, const FVector2D&, float, float); static FRotator RInterpTo(const FRotator&, const FRotator&, float, float); static FRotator RInterpConstantTo(const FRotator&, const FRotator&, float, float); static FQuat QInterpTo(const FQuat&, const FQuat&, float, float); static FLinearColor CInterpTo(const FLinearColor&, const FLinearColor&, float, float);
	template<class T> static constexpr auto DegreesToRadians(const T& V) { if constexpr (std::is_same_v<T, float>) { return V * 0.0174533f; } else { return double(V) * 0.0174533; } }
	template<class T> static constexpr auto RadiansToDegrees(const T& V) { if constexpr (std::is_same_v<T, float>) { return V * 57.29578f; } else { return double(V) * 57.29578; } }
	template<UEStub::CFloat T, UEStub::CFloat U> static auto FindDeltaAngleDegrees(T A, U B) -> decltype(A * B) { return A * B; } template<UEStub::CFloat T> static T UnwindDegrees(T A) { return A; } template<UEStub::CFloat T> static T UnwindRadians(T A) { return A; }
	static float GetMappedRangeValueClamped(const FVector2f& In, const FVector2f& Out, const float V); static double GetMappedRangeValueClamped(const FVector2D& In, const FVector2D& Out, const double V);
	static float PerlinNoise1D(float); static float PerlinNoise2D(const FVector2D&); static float PerlinNoise3D(const FVector&);
	static FVector ClosestPointOnSegment(const FVector&, const FVector&, const FVector&); static float PointDistToSegment(const FVector&, const FVector&, const FVector&); static float PointDistToLine(const FVector&, const FVector&, const FVector&); static double PointDistToSegmentSquared(const FVector&, const FVector&, const FVector&); static FVector ClosestPointOnLine(const FVector&, const FVector&, const FVector&);
	static bool LineBoxIntersection(const FBox&, const FVector&, const FVector&, const FVector&); template<UEStub::CInt T> static constexpr T RoundUpToPowerOfTwo(T V) { return V; }
	template<UEStub::CFloat T> static T GridSnap(T A, T B) { return A; }
	template<class T> static T CubicInterp(const T& P0, const T& T0, const T& P1, const T& T1, const float& A) { return P0; }
};

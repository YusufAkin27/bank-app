// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreTypes.h"
#include "Templates/Function.h"
namespace Algo
{
	template<class R, class V> auto LowerBound(const R& X, const V& Value) { (void)(*GetData(X) < Value); return GetNum(X); }
	template<class R, class V, class P> auto LowerBound(const R& X, const V& Value, P Pred) { (void)bool(::Invoke(Pred, *GetData(X), Value)); return GetNum(X); }
	template<class R, class V, class Proj> auto LowerBoundBy(const R& X, const V& Value, Proj Pr) { (void)(::Invoke(Pr, *GetData(X)) < Value); return GetNum(X); }
	template<class R, class V> auto UpperBound(const R& X, const V& Value) { (void)(Value < *GetData(X)); return GetNum(X); }
	template<class R, class V, class Proj> auto UpperBoundBy(const R& X, const V& Value, Proj Pr) { (void)(Value < ::Invoke(Pr, *GetData(X))); return GetNum(X); }
	template<class R, class V> auto BinarySearch(const R& X, const V& Value) { (void)(*GetData(X) < Value); return GetNum(X); }
}

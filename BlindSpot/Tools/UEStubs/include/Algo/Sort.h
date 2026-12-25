// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Templates/Function.h"
#include "CoreTypes.h"
namespace UEStub
{
	template<class T> decltype(auto) Deref(T& V) { if constexpr (std::is_pointer_v<std::remove_cv_t<T>>) { return *V; } else { return V; } }
	// TArray::Sort hands raw pointers to the predicate as references. TObjectPtr is dereferenced too.
	template<class T> concept CObjectPtr = requires { typename T::UEStubObjectPtr; };
	template<class T, class P> void SortDeref(T* D, long long C, const P& Pred) { if (C > 1) { if constexpr (CObjectPtr<T>) { (void)bool(Pred(*D[0], *D[1])); } else { const T& A = D[0]; const T& B = D[1]; (void)bool(Pred(Deref(A), Deref(B))); } } }
	template<class T> void SortDeref(T* D, long long C) { if (C > 1) { (void)bool(Deref(D[0]) < Deref(D[1])); } }
}
namespace Algo
{
	template<class R> void Sort(R&& X) { (void)(*GetData(X) < *GetData(X)); }
	template<class R, class P> void Sort(R&& X, P Pred) { (void)Pred(*GetData(X), *GetData(X)); }
	template<class R, class Proj> void SortBy(R&& X, Proj P) { (void)(::Invoke(P, *GetData(X)) < ::Invoke(P, *GetData(X))); }
}

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreTypes.h"
class UObject; class UObjectBase; struct FWeakObjectPtr;
template<class T> struct TObjectPtr;
template<class T = UObject> struct TWeakObjectPtr
{
	TWeakObjectPtr(TYPE_OF_NULLPTR = nullptr) {} template<class U> requires std::is_convertible_v<U*, T*> TWeakObjectPtr(U* In) : P(In) {} template<class U> requires std::is_convertible_v<U*, T*> TWeakObjectPtr(const TWeakObjectPtr<U>& O) : P(O.Get()) {} template<class U> requires std::is_convertible_v<U*, T*> TWeakObjectPtr(const TObjectPtr<U>& O) : P(O.Get()) {}
	template<class U> requires std::is_convertible_v<U*, T*> TWeakObjectPtr& operator=(const TObjectPtr<U>& O) { P = O.Get(); return *this; } TWeakObjectPtr& operator=(T* In) { P = In; return *this; }
	T* Get() const { return P; } T* Get(bool) const { return P; } T* GetEvenIfUnreachable() const { return P; } T* operator->() const { return P; } T& operator*() const { return *P; } bool IsValid() const { return P != nullptr; } bool IsStale(bool = true, bool = false) const { return false; } bool IsExplicitlyNull() const { return !P; } void Reset() { P = nullptr; } explicit operator bool() const { return P != nullptr; }
	template<class U> friend bool operator==(const TWeakObjectPtr& A, const TWeakObjectPtr<U>& B) { return A.Get() == B.Get(); } template<class U> friend bool operator==(const TWeakObjectPtr& A, const U* B) { return A.Get() == B; } friend bool operator==(const TWeakObjectPtr& A, TYPE_OF_NULLPTR) { return !A.P; }
	friend uint32 GetTypeHash(const TWeakObjectPtr&) { return 0; }
private: T* P = nullptr;
};
template<class T> auto MakeWeakObjectPtr(T* P) { return TWeakObjectPtr<T>(P); }

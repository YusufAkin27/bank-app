// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Containers/Array.h"
template<class T> struct TObjectPtr
{
	using ElementType = T; using UEStubObjectPtr = void;
	TObjectPtr() = default; TObjectPtr(const TObjectPtr&) = default; TObjectPtr(TObjectPtr&&) = default; TObjectPtr(TYPE_OF_NULLPTR) {}
	template<class U> requires (!std::is_same_v<T, U> && std::is_convertible_v<U*, T*>) TObjectPtr(const TObjectPtr<U>& O) : P(O.Get()) {}
	template<class U> requires (!std::is_same_v<TObjectPtr, std::decay_t<U>> && std::is_convertible_v<U, T*> && !requires { typename std::decay_t<U>::UEStubObjectPtr; }) TObjectPtr(const U& O) : P(O) {}
	TObjectPtr& operator=(const TObjectPtr&) = default; TObjectPtr& operator=(TObjectPtr&&) = default; TObjectPtr& operator=(TYPE_OF_NULLPTR) { P = nullptr; return *this; }
	template<class U> requires (!std::is_same_v<TObjectPtr, std::decay_t<U>> && std::is_convertible_v<U, T*>) TObjectPtr& operator=(U&& O) { P = O; return *this; }
	T* Get() const { return P; } T* operator->() const { return P; } T& operator*() const { return *P; } operator T*() const { return P; } explicit operator bool() const { return P != nullptr; } bool operator!() const { return P == nullptr; } bool IsNull() const { return !P; }
	template<class U> bool operator==(const TObjectPtr<U>& O) const { return P == O.Get(); } template<class U> bool operator==(U* O) const { return P == O; } bool operator==(TYPE_OF_NULLPTR) const { return !P; }
	friend uint32 GetTypeHash(const TObjectPtr&) { return 0; }
private: T* P = nullptr;
};
template<class T> auto ToRawPtr(const TObjectPtr<T>& P) { return P.Get(); } template<class T> T* ToRawPtr(T* P) { return P; }
template<class T, class A> const TArray<T*, A>& ToRawPtrTArrayUnsafe(const TArray<TObjectPtr<T>, A>&); template<class T, class A> const TArray<T*, A>& ObjectPtrDecay(const TArray<TObjectPtr<T>, A>&);

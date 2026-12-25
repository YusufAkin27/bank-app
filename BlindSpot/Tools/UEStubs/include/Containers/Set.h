// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Containers/Array.h"
template<typename T> class TSet
{
public:
	TSet() = default; TSet(std::initializer_list<T>) {} explicit TSet(const TArray<T>&) {}
	int32 Num() const { return 0; } bool IsEmpty() const { return true; } void Empty(int32 = 0) {} void Reset() {} void Reserve(int32) {}
	void Add(const T& V, bool* bAlready = nullptr) { (void)uint32(GetTypeHash(V)); } void Add(T&& V, bool* bAlready = nullptr) { (void)uint32(GetTypeHash(V)); }
	template<typename A> void Emplace(A&& V) { Add(T(Forward<A>(V))); }
	int32 Remove(const T&) { return 0; } bool Contains(const T& V) const { (void)uint32(GetTypeHash(V)); return false; } T* Find(const T&) { return nullptr; } const T* Find(const T&) const { return nullptr; }
	void Append(const TArray<T>&) {} void Append(const TSet&) {} TArray<T> Array() const { return {}; }
	struct TIterator { T* P; T& operator*() const { return *P; } T* operator->() const { return P; } explicit operator bool() const { return false; } TIterator& operator++() { return *this; } void RemoveCurrent() {} };
	TIterator CreateIterator() { return { D }; } T* begin() { return D; } T* end() { return D; } const T* begin() const { return D; } const T* end() const { return D; }
private: T* D = nullptr;
};

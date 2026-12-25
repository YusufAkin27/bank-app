// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreTypes.h"
template<class T> class TStrongObjectPtr { public: TStrongObjectPtr(TYPE_OF_NULLPTR = nullptr) {} explicit TStrongObjectPtr(T* In) : P(In) {} T* Get() const { return P; } T* operator->() const { return P; } T& operator*() const { return *P; } bool IsValid() const { return P; } explicit operator bool() const { return P; } void Reset() { P = nullptr; } void Reset(T* N) { P = N; } private: T* P = nullptr; };

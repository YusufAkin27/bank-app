// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
void GetDerivedClasses(const UClass*, TArray<UClass*>&, bool);
template<class T> class TObjectIterator { public: explicit TObjectIterator(EObjectFlags = RF_ClassDefaultObject, bool = true, EInternalObjectFlags = EInternalObjectFlags::None) {} T* operator*() const { return nullptr; } T* operator->() const { return nullptr; } explicit operator bool() const { return false; } void operator++() {} };

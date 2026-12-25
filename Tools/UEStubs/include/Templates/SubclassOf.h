// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Class.h"
template<class T> class TSubclassOf { public: TSubclassOf() = default; TSubclassOf(UClass* C) : P(C) {} TSubclassOf(TYPE_OF_NULLPTR) {} TSubclassOf(const TObjectPtr<UClass>& C) : P(C.Get()) {} template<class U> requires std::is_convertible_v<U*, T*> TSubclassOf(const TSubclassOf<U>& O) : P(O.Get()) {} UClass* Get() const { return P; } UClass* operator*() const { return P; } operator UClass*() const { return P; } UClass* operator->() const { return P; } T* GetDefaultObject() const { return nullptr; } friend uint32 GetTypeHash(const TSubclassOf&) { return 0; } private: UClass* P = nullptr; };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/World.h"
#include "GameFramework/Actor.h"
template<class T> class TActorIterator { public: explicit TActorIterator(const UWorld*, TSubclassOf<AActor> = nullptr) { static_assert(std::is_base_of_v<AActor, T>); (void)T::StaticClass(); } T* operator*() const { return nullptr; } T* operator->() const { return nullptr; } explicit operator bool() const { return false; } void operator++() {} bool operator!=(const TActorIterator&) const { return false; } };
template<class T> class TActorRange { public: explicit TActorRange(const UWorld* W) : It(W) {} TActorIterator<T> begin() const { return It; } TActorIterator<T> end() const { return It; } private: TActorIterator<T> It; };

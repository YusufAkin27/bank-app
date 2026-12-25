// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
struct ConstructorHelpers { template<class T> struct FObjectFinder { TObjectPtr<T> Object; FObjectFinder(const TCHAR*, uint32 = LOAD_None); bool Succeeded() const; }; template<class T> struct FObjectFinderOptional { FObjectFinderOptional(const TCHAR*, uint32 = LOAD_None); T* Get(); bool Succeeded(); }; template<class T> struct FClassFinder { TSubclassOf<T> Class; FClassFinder(const TCHAR*); bool Succeeded() const; }; };

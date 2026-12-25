// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
struct FSoftObjectPath { UE_STUB_STRUCT(FSoftObjectPath) FSoftObjectPath(); FSoftObjectPath(const FString&); explicit FSoftObjectPath(const TCHAR*); FSoftObjectPath(const UObject*); FString ToString() const; bool IsNull() const; bool IsValid() const; UObject* TryLoad(void* = nullptr) const; UObject* ResolveObject() const; FString GetAssetName() const; FString GetLongPackageName() const; bool operator==(const FSoftObjectPath&) const; friend uint32 GetTypeHash(const FSoftObjectPath&); };
struct FSoftClassPath : FSoftObjectPath { using FSoftObjectPath::FSoftObjectPath; template<class T> UClass* TryLoadClass() const { return nullptr; } };

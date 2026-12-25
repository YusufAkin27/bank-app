// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "Templates/SubclassOf.h"
template<class T> T* NewObject(UObject* Outer = nullptr) { (void)T::StaticClass(); return nullptr; }
template<class T> T* NewObject(UObject* Outer, FName Name, EObjectFlags = RF_NoFlags, UObject* = nullptr) { (void)T::StaticClass(); return nullptr; }
template<class T> T* NewObject(UObject* Outer, const UClass* Class, FName Name = NAME_None, EObjectFlags = RF_NoFlags, UObject* = nullptr) { return nullptr; }
template<class T> T* DuplicateObject(T const* Source, UObject* Outer, const FName = NAME_None) { return nullptr; }
template<class T> const T* GetDefault() { (void)T::StaticClass(); return nullptr; } template<class T> const T* GetDefault(const UClass*) { return nullptr; } template<class T> T* GetMutableDefault() { return nullptr; }
template<class T> T* FindObject(UObject* Outer, const TCHAR* Name, bool = false) { return nullptr; } template<class T> T* FindFirstObject(const TCHAR* Name) { return nullptr; } template<class T> T* LoadObject(UObject* Outer, const TCHAR* Name, const TCHAR* = nullptr, uint32 = LOAD_None) { (void)T::StaticClass(); return nullptr; } template<class T> UClass* LoadClass(UObject* Outer, const TCHAR* Name, const TCHAR* = nullptr, uint32 = LOAD_None) { return nullptr; }
FName MakeUniqueObjectName(UObject*, const UClass*, FName = NAME_None); void GetDerivedClasses(const UClass*, TArray<UClass*>&, bool = true);
struct FCoreUObjectDelegates { static TMulticastDelegate<void(const FString&)> PreLoadMap; static TMulticastDelegate<void(UWorld*)> PostLoadMapWithWorld; static FSimpleMulticastDelegate& GetPostGarbageCollect(); };
struct FReferenceCollector { template<class T> void AddReferencedObject(TObjectPtr<T>&, const UObject* = nullptr) {} };
UObject* StaticLoadObject(UClass* Class, UObject* InOuter, const TCHAR* Name, const TCHAR* Filename = nullptr, uint32 LoadFlags = LOAD_None); UObject* StaticFindObject(UClass* Class, UObject* InOuter, const TCHAR* Name, bool bExactClass = false);
FString GetNameSafe(const UObject* Object); FString GetPathNameSafe(const UObject* Object);

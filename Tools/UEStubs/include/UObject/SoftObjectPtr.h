// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/SoftObjectPath.h"
template<class T = UObject> struct TSoftObjectPtr
{
	TSoftObjectPtr(TYPE_OF_NULLPTR = nullptr) {} template<class U> requires std::is_convertible_v<U*, T*> TSoftObjectPtr(U*) {} template<class U> requires std::is_convertible_v<U*, T*> TSoftObjectPtr(const TObjectPtr<U>&) {} explicit TSoftObjectPtr(FSoftObjectPath) {} template<class U> requires std::is_convertible_v<U*, T*> TSoftObjectPtr(const TSoftObjectPtr<U>&) {}
	T* Get() const { return nullptr; } T* operator->() const { return nullptr; } T& operator*() const { return *Get(); } bool IsValid() const { return false; } bool IsNull() const { return true; } bool IsPending() const { return false; } explicit operator bool() const { return false; } void Reset() {} FString ToString() const; const FSoftObjectPath& ToSoftObjectPath() const; FString GetAssetName() const; FString GetLongPackageName() const; const FSoftObjectPath& GetUniqueID() const; T* LoadSynchronous() const { static_assert(sizeof(T) > 0, "LoadSynchronous needs the asset type to be complete"); (void)T::StaticClass(); return nullptr; }
	template<class U> bool operator==(const TSoftObjectPtr<U>&) const { return true; } friend uint32 GetTypeHash(const TSoftObjectPtr&) { return 0; }
};
template<class T = UObject> struct TSoftClassPtr { TSoftClassPtr() {} TSoftClassPtr(TYPE_OF_NULLPTR) {} TSoftClassPtr(const UClass*) {} explicit TSoftClassPtr(const FSoftObjectPath&) {} UClass* Get() const { return nullptr; } UClass* operator*() const { return nullptr; } bool IsNull() const { return true; } bool IsValid() const { return false; } bool IsPending() const { return false; } explicit operator bool() const { return false; } FString ToString() const; const FSoftObjectPath& ToSoftObjectPath() const; FString GetAssetName() const; UClass* LoadSynchronous() const { return nullptr; } };

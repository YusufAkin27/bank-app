// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
class UInterface : public UObject { UE_STUB_CLASS(UInterface, UObject) };
class IInterface {};
template<class T> class TScriptInterface { public: UObject* GetObject() const; T* GetInterface() const; explicit operator bool() const; TScriptInterface() {} TScriptInterface(TYPE_OF_NULLPTR) {} template<class U> requires (std::is_base_of_v<T, U> && std::is_base_of_v<UObject, U>) TScriptInterface(U*) {} template<class U> requires (std::is_base_of_v<T, U> && std::is_base_of_v<UObject, U>) TScriptInterface(TObjectPtr<U>) {} void SetObject(UObject*); void SetInterface(T*); T* operator->() const; };

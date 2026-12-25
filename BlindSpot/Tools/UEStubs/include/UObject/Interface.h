// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
class UInterface : public UObject { UE_STUB_CLASS(UInterface, UObject) };
class IInterface {};
template<class T> class TScriptInterface { public: UObject* GetObject() const; T* GetInterface() const; explicit operator bool() const; T* operator->() const; };

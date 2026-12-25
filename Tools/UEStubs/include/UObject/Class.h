// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
class UField : public UObject { UE_STUB_CLASS(UField, UObject) };
class UStruct : public UField { UE_STUB_CLASS(UStruct, UField) UStruct* GetSuperStruct() const; bool IsChildOf(const UStruct*) const; template<class T> bool IsChildOf() const { return true; } };
class UScriptStruct : public UStruct { UE_STUB_CLASS(UScriptStruct, UStruct) };
class UFunction : public UStruct { UE_STUB_CLASS(UFunction, UStruct) };
class UEnum : public UField { UE_STUB_CLASS(UEnum, UField) FString GetNameStringByValue(int64) const; FString GetNameStringByIndex(int32) const; FName GetNameByValue(int64) const; int64 GetValueByName(FName, EGetByNameFlags = EGetByNameFlags::None) const; int64 GetValueByNameString(const FString&, EGetByNameFlags = EGetByNameFlags::None) const; FText GetDisplayNameTextByValue(int64) const; int32 NumEnums() const; int64 GetMaxEnumValue() const; bool IsValidEnumValue(int64) const; };
class UClass : public UStruct { UE_STUB_CLASS(UClass, UStruct) template<class T> T* GetDefaultObject() const { return nullptr; } UObject* GetDefaultObject(bool = true) const; bool HasAnyClassFlags(EClassFlags) const; bool ImplementsInterface(const UClass*) const; UClass* GetSuperClass() const; UFunction* FindFunctionByName(FName) const; };
template<class T> UEnum* StaticEnum(); template<class T> UScriptStruct* TBaseStructureGetStub();

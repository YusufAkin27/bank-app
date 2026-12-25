// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "UObject/SoftObjectPtr.h"
struct FTableRowBase { UE_STUB_STRUCT(FTableRowBase) virtual ~FTableRowBase() {} virtual void OnPostDataImport(const class UDataTable*, const FName, TArray<FString>&) {} virtual void OnDataTableChanged(const class UDataTable*, const FName) {} };
class UDataTable : public UObject
{
	UE_STUB_CLASS(UDataTable, UObject) TObjectPtr<UScriptStruct> RowStruct; const TMap<FName, uint8*>& GetRowMap() const; const UScriptStruct* GetRowStruct() const; TArray<FName> GetRowNames() const; uint8* FindRowUnchecked(FName) const;
	template<class T> T* FindRow(FName RowName, const TCHAR* ContextString, bool bWarnIfRowMissing = true) const { static_assert(std::is_base_of_v<FTableRowBase, T>); (void)T::StaticStruct(); return nullptr; } template<class T> T* FindRow(FName RowName, const FString& ContextString, bool bWarnIfRowMissing = true) const { static_assert(std::is_base_of_v<FTableRowBase, T>); return nullptr; }
	template<class T> void GetAllRows(const TCHAR*, TArray<T*>&) const { static_assert(std::is_base_of_v<FTableRowBase, T>); } template<class T> void GetAllRows(const FString&, TArray<T*>&) const {}
	template<class T> void ForeachRow(const TCHAR* ContextString, TFunctionRef<void(const FName& Key, const T& Value)> Predicate) const { static_assert(std::is_base_of_v<FTableRowBase, T>); } template<class T> void ForeachRow(const FString& ContextString, TFunctionRef<void(const FName& Key, const T& Value)> Predicate) const {}
	void AddRow(FName, const FTableRowBase&); void RemoveRow(FName); void EmptyTable();
};

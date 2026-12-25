// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/ObjectMacros.h"
#include "UObject/ObjectPtr.h"
struct FReferenceCollector; struct FPropertyChangedEvent; class FArchive; class ITargetPlatform;
struct FObjectInitializer
{
	static FObjectInitializer& Get(); UObject* GetObj() const; UObject* GetArchetype() const;
	template<class R> R* CreateDefaultSubobject(UObject* Outer, FName Name, bool bTransient = false) const; template<class R, class C> R* CreateDefaultSubobject(UObject* Outer, FName Name, bool bTransient = false) const; template<class R> R* CreateOptionalDefaultSubobject(UObject* Outer, FName Name, bool bTransient = false) const;
	template<class T> const FObjectInitializer& SetDefaultSubobjectClass(FName Name) const { return *this; } const FObjectInitializer& DoNotCreateDefaultSubobject(FName) const; 
};
class UObjectBase { public: UClass* GetClass() const; UObject* GetOuter() const; FName GetFName() const; uint32 GetUniqueID() const; bool IsValidLowLevelFast(bool = true) const; };
class UObject : public UObjectBase
{
public:
	using ThisClass = UObject; static UClass* StaticClass(); UObject(); UObject(const FObjectInitializer&); virtual ~UObject(); UObject(const UObject&) = delete; UObject& operator=(const UObject&) = delete;
	FString GetName() const; void GetName(FString&) const; FString GetPathName(const UObject* StopOuter = nullptr) const; FString GetFullName(const UObject* StopOuter = nullptr) const; bool HasAnyFlags(EObjectFlags) const; void SetFlags(EObjectFlags); void ClearFlags(EObjectFlags); bool IsTemplate(EObjectFlags = RF_ArchetypeObject | RF_ClassDefaultObject) const; UPackage* GetPackage() const; UPackage* GetOutermost() const; bool IsIn(const UObject*) const;
	template<class T> T* GetTypedOuter() const { return nullptr; } bool IsA(const UClass*) const; template<class T> bool IsA() const { (void)T::StaticClass(); return false; } template<class T> bool Implements() const { static_assert(std::is_base_of_v<UObject, T>, "Implements<> takes the U class of an interface"); return false; }
	virtual UWorld* GetWorld() const; virtual void PostInitProperties(); virtual void PostLoad(); virtual void BeginDestroy(); virtual void FinishDestroy(); virtual bool IsReadyForFinishDestroy(); virtual void Serialize(FArchive&); virtual bool IsEditorOnly() const; virtual bool IsSupportedForNetworking() const; virtual void ProcessEvent(class UFunction*, void*); virtual void PostCDOContruct();
	void SaveConfig(uint64 = 0, const TCHAR* = nullptr, void* = nullptr, bool = true); void LoadConfig(UClass* = nullptr, const TCHAR* = nullptr, uint32 = 0, void* = nullptr); bool TryUpdateDefaultConfigFile(const FString& = FString(), bool = true); void AddToRoot(); void RemoveFromRoot(); bool IsRooted() const; bool Modify(bool = true); bool MarkPackageDirty() const; void MarkAsGarbage(); UFunction* FindFunction(FName) const;
	template<class R> R* CreateDefaultSubobject(FName Name, bool bTransient = false) { (void)R::StaticClass(); static_assert(std::is_base_of_v<UObject, R>); return nullptr; } template<class R, class C> R* CreateDefaultSubobject(FName Name, bool bTransient = false) { static_assert(std::is_base_of_v<R, C>); return nullptr; } template<class R> R* CreateOptionalDefaultSubobject(FName Name, bool bTransient = false) { return nullptr; }
#if WITH_EDITOR
	virtual void PostEditChangeProperty(FPropertyChangedEvent&);
#endif
	static void AddReferencedObjects(UObject*, FReferenceCollector&);
	virtual void PostInterpChange(void*);
	virtual void Rename_Stub();
	friend uint32 GetTypeHash(const UObject*) { return 0; }
};
bool IsValid(const UObject*); inline bool IsValidChecked(const UObject* O) { return IsValid(O); }
#include "UObject/Class.h"
#include "Templates/Casts.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/Package.h"
#include "Templates/SubclassOf.h"

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
#define UPROPERTY(...)
#define UFUNCTION(...)
#define USTRUCT(...)
#define UCLASS(...)
#define UENUM(...)
#define UMETA(...)
#define UPARAM(...)
#define UINTERFACE(...)
#define UDELEGATE(...)
#define UE_STUB_CAT_INNER(A, B, C, D) A##B##C##D
#define UE_STUB_CAT(A, B, C, D) UE_STUB_CAT_INNER(A, B, C, D)
#define GENERATED_BODY(...) UE_STUB_CAT(CURRENT_FILE_ID, _, __LINE__, _GENERATED_BODY)
#define GENERATED_USTRUCT_BODY(...) GENERATED_BODY()
enum EObjectFlags { RF_NoFlags = 0, RF_Public = 1, RF_Standalone = 2, RF_Transactional = 8, RF_ClassDefaultObject = 0x10, RF_ArchetypeObject = 0x20, RF_Transient = 0x40, RF_BeginDestroyed = 0x8000, RF_DuplicateTransient = 0x200000 };
inline constexpr EObjectFlags operator|(EObjectFlags A, EObjectFlags B) { return EObjectFlags(int(A) | int(B)); }
enum EClassFlags { CLASS_None = 0, CLASS_Abstract = 1, CLASS_DefaultConfig = 2, CLASS_Config = 4, CLASS_Transient = 8, CLASS_Deprecated = 0x2000000, CLASS_NewerVersionExists = int(0x80000000) };
inline constexpr EClassFlags operator|(EClassFlags A, EClassFlags B) { return EClassFlags(int(A) | int(B)); }
enum class EInternalObjectFlags : int32 { None = 0 };
enum class EGetByNameFlags { None = 0, ErrorIfNotFound = 1, CaseSensitive = 2 };
enum ELoadFlags { LOAD_None = 0, LOAD_Quiet = 0x2000, LOAD_NoWarn = 2 };
struct FObjectInitializer; class UPackage; class UClass; class UScriptStruct;
#define UE_STUB_CLASS(TClass, TSuper) public: using Super = TSuper; using ThisClass = TClass; static UClass* StaticClass(); TClass(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); virtual ~TClass(); TClass(const TClass&) = delete; TClass& operator=(const TClass&) = delete;
#define UE_STUB_CLASS_NODEFAULT(TClass, TSuper) public: using Super = TSuper; using ThisClass = TClass; static UClass* StaticClass(); TClass(const FObjectInitializer& ObjectInitializer); virtual ~TClass(); TClass(const TClass&) = delete; TClass& operator=(const TClass&) = delete;
#define UE_STUB_STRUCT(TStruct) static UScriptStruct* StaticStruct();

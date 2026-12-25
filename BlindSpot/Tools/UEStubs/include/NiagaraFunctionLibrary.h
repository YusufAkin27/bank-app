// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Kismet/BlueprintFunctionLibrary.h"
#include "NiagaraCommon.h"
#include "Components/SceneComponent.h"
class UNiagaraComponent; class UNiagaraSystem;
class UNiagaraFunctionLibrary : public UBlueprintFunctionLibrary { UE_STUB_CLASS(UNiagaraFunctionLibrary, UBlueprintFunctionLibrary) static UNiagaraComponent* SpawnSystemAtLocation(const UObject*, UNiagaraSystem*, FVector Location, FRotator = FRotator::ZeroRotator, FVector Scale = FVector(1.f), bool bAutoDestroy = true, bool bAutoActivate = true, ENCPoolMethod = ENCPoolMethod::None, bool = true); };

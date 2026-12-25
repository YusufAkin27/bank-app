// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/PrimitiveComponent.h"
class UNiagaraSystem;
class UFXSystemComponent : public UPrimitiveComponent { UE_STUB_CLASS(UFXSystemComponent, UPrimitiveComponent) virtual void SetFloatParameter(FName, float); };
class UNiagaraComponent : public UFXSystemComponent { UE_STUB_CLASS(UNiagaraComponent, UFXSystemComponent) void SetAsset(UNiagaraSystem*, bool bResetExistingOverrideParameters = true); UNiagaraSystem* GetAsset() const; void SetVariableFloat(FName, float); void SetVariableInt(FName, int32); void SetVariableVec3(FName, FVector); void SetVariableVec2(FName, FVector2D); void SetVariableLinearColor(FName, const FLinearColor&); void SetVariablePosition(FName, FVector); void SetVariableBool(FName, bool); void ResetSystem(); };

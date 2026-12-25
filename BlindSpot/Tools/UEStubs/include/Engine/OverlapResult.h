// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/EngineTypes.h"
struct FOverlapResult { UE_STUB_STRUCT(FOverlapResult) TWeakObjectPtr<UPrimitiveComponent> Component; int32 ItemIndex; uint32 bBlockingHit : 1; AActor* GetActor() const; UPrimitiveComponent* GetComponent() const; };

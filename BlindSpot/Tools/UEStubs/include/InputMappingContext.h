// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "EnhancedActionKeyMapping.h"
class UInputMappingContext : public UObject { UE_STUB_CLASS(UInputMappingContext, UObject) FEnhancedActionKeyMapping& MapKey(const UInputAction* Action, FKey ToKey); void UnmapKey(const UInputAction*, FKey); void UnmapAllKeysFromAction(const UInputAction*); void UnmapAll(); const TArray<FEnhancedActionKeyMapping>& GetMappings() const; };

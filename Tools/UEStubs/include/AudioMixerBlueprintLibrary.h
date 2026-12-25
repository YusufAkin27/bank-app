// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Kismet/BlueprintFunctionLibrary.h"
class USoundEffectSubmixPreset;
class UAudioMixerBlueprintLibrary : public UBlueprintFunctionLibrary { UE_STUB_CLASS(UAudioMixerBlueprintLibrary, UBlueprintFunctionLibrary) static void AddMasterSubmixEffect(const UObject* WorldContextObject, USoundEffectSubmixPreset*); static void RemoveMasterSubmixEffect(const UObject* WorldContextObject, USoundEffectSubmixPreset*); static void ClearMasterSubmixEffects(const UObject*); };

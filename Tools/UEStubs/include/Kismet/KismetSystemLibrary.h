// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Kismet/BlueprintFunctionLibrary.h"
class APlayerController;
namespace EQuitPreference { enum Type : int { Quit, Background }; }
class UKismetSystemLibrary : public UBlueprintFunctionLibrary { UE_STUB_CLASS(UKismetSystemLibrary, UBlueprintFunctionLibrary) static void QuitGame(const UObject*, APlayerController*, TEnumAsByte<EQuitPreference::Type>, bool bIgnorePlatformRestrictions); static bool GetSupportedFullscreenResolutions(TArray<FIntPoint>&); static bool GetConvenientWindowedResolutions(TArray<FIntPoint>&); static void ExecuteConsoleCommand(const UObject*, const FString&, APlayerController* = nullptr); static FString GetDisplayName(const UObject*); };

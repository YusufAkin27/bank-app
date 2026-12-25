// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Kismet/BlueprintFunctionLibrary.h"
#include "Blueprint/UserWidget.h"
#include "Rendering/RenderingCommon.h"
#include "Engine/EngineBaseTypes.h"
class UWidgetBlueprintLibrary : public UBlueprintFunctionLibrary { UE_STUB_CLASS(UWidgetBlueprintLibrary, UBlueprintFunctionLibrary) static void SetColorVisionDeficiencyType(EColorVisionDeficiency Type, float Severity, bool CorrectDeficiency, bool ShowCorrectionWithDeficiency); static void SetInputMode_GameOnly(APlayerController*, const bool = false); static void SetFocusToGameViewport(); };

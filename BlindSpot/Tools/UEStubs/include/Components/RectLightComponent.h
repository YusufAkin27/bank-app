// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/LocalLightComponent.h"
class UTexture;
class URectLightComponent : public ULocalLightComponent { UE_STUB_CLASS(URectLightComponent, ULocalLightComponent) float SourceWidth; float SourceHeight; float BarnDoorAngle; float BarnDoorLength; void SetSourceTexture(UTexture*); void SetSourceWidth(float); void SetSourceHeight(float); void SetBarnDoorAngle(float); void SetBarnDoorLength(float); };

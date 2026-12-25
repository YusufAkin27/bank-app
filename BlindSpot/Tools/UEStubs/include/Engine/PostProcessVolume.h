// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "GameFramework/Volume.h"
#include "Engine/Scene.h"
class APostProcessVolume : public AVolume { UE_STUB_CLASS(APostProcessVolume, AVolume) FPostProcessSettings Settings; float Priority; float BlendRadius; float BlendWeight; uint32 bEnabled : 1; uint32 bUnbound : 1; void AddOrUpdateBlendable(TScriptInterface<IBlendableInterface>, float = 1.f); };

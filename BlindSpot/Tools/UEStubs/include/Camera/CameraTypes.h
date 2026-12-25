// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/Scene.h"
namespace ECameraProjectionMode { enum Type : int { Perspective, Orthographic }; }
struct FMinimalViewInfo { FVector Location; FRotator Rotation; float FOV; float DesiredFOV; float AspectRatio; uint32 bConstrainAspectRatio : 1; float PostProcessBlendWeight; FPostProcessSettings PostProcessSettings; };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
struct FAnchors { FVector2D Minimum; FVector2D Maximum; FAnchors(); FAnchors(float); FAnchors(float Horizontal, float Vertical); FAnchors(float MinX, float MinY, float MaxX, float MaxY); };

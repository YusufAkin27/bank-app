// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
namespace EWindowMode { enum Type : int { Fullscreen, WindowedFullscreen, Windowed, NumWindowModes }; Type ConvertIntToWindowMode(int32); }

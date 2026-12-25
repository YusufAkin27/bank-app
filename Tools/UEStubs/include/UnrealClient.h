// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
class FViewport { public: FIntPoint GetSizeXY() const; };
struct FScreenshotRequest { static void RequestScreenshot(bool bInShowUI); static void RequestScreenshot(const FString& InFilename, bool bInShowUI, bool bAddFilenameSuffix, bool bHdrScreenshot = false); static bool IsScreenshotRequested(); static void Reset(); };

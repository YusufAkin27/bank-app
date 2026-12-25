// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
class FPaths { public: static FString ProjectContentDir(); static FString ProjectSavedDir(); static FString ProjectDir(); static FString ProjectConfigDir(); template<class... T> static FString Combine(T&&...) { return {}; } static bool FileExists(const FString&); static FString GetBaseFilename(const FString&, bool = true); static FString ConvertRelativePathToFull(const FString&); };

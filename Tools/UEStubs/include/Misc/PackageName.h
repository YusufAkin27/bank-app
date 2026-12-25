// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
class UPackage;
class FPackageName { public: static bool DoesPackageExist(const FString&, FString* OutFilename = nullptr, bool = true); static FString GetShortName(const FString&); static FString GetShortName(const UPackage*); static FString GetShortName(const FName&); static FString GetShortName(const TCHAR*); static bool IsValidLongPackageName(const FString&, bool = false, FText* = nullptr); static FString ObjectPathToPackageName(const FString&); };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
struct FFileHelper { static bool LoadFileToArray(TArray<uint8>&, const TCHAR*, uint32 = 0); static bool LoadFileToString(FString&, const TCHAR*, uint32 = 0, uint32 = 0); static bool SaveStringToFile(FStringView, const TCHAR*); static bool SaveArrayToFile(TArrayView<const uint8>, const TCHAR*); };

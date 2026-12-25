// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
class FCsvParser { public: typedef TArray<TArray<const TCHAR*>> FRows; explicit FCsvParser(FString); const FRows& GetRows() const; };

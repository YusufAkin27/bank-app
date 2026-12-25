// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Internationalization/Internationalization.h"
class FCulture { public: const FString& GetName() const; const FString& GetTwoLetterISOLanguageName() const; const FString& GetDisplayName() const; };

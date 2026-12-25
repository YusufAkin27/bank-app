// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Internationalization/Text.h"
class FInternationalization { public: static FInternationalization& Get(); bool SetCurrentCulture(const FString&); bool SetCurrentLanguageAndLocale(const FString&); FCulturePtr GetCulture(const FString&); typedef TSharedRef<FCulture, ESPMode::ThreadSafe> FCultureRef; FCultureRef GetCurrentCulture() const; FCultureRef GetCurrentLanguage() const; FCultureRef GetDefaultCulture() const; FCultureRef GetDefaultLanguage() const; FCultureRef GetInvariantCulture() const; };

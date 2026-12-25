// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "Engine/StreamableManager.h"
class UAssetManager : public UObject { UE_STUB_CLASS(UAssetManager, UObject) static UAssetManager& Get(); static FStreamableManager& GetStreamableManager(); };

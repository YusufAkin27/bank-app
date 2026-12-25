// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Interface.h"
class UInputMappingContext;
struct FModifyContextOptions { uint8 bIgnoreAllPressedKeysUntilRelease : 1; uint8 bForceImmediately : 1; uint8 bNotifyUserSettings : 1; FModifyContextOptions(); };
class IEnhancedInputSubsystemInterface { public: virtual ~IEnhancedInputSubsystemInterface(); virtual void ClearAllMappings(); virtual void AddMappingContext(const UInputMappingContext*, int32 Priority, const FModifyContextOptions& = FModifyContextOptions()); virtual void RemoveMappingContext(const UInputMappingContext*, const FModifyContextOptions& = FModifyContextOptions()); virtual void RequestRebuildControlMappings(const FModifyContextOptions& = FModifyContextOptions(), int32 RebuildTypeStub = 0); virtual bool HasMappingContext(const UInputMappingContext*) const; };

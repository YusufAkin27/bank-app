// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Interface.h"
#include "GameplayTagContainer.h"
class UGameplayTagAssetInterface : public UInterface { UE_STUB_CLASS(UGameplayTagAssetInterface, UInterface) };
class IGameplayTagAssetInterface { public: using UClassType = UGameplayTagAssetInterface; virtual ~IGameplayTagAssetInterface() {} virtual void GetOwnedGameplayTags(FGameplayTagContainer& TagContainer) const = 0; virtual bool HasMatchingGameplayTag(FGameplayTag) const; };

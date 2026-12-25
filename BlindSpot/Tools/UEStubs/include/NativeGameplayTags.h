// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "GameplayTagContainer.h"
#include "UObject/ObjectMacros.h"
enum class ENativeGameplayTagToken { PRIVATE_USE_MACRO_INSTEAD };
class FNativeGameplayTag { public: FNativeGameplayTag(FName PluginName, FName ModuleName, FName TagName, const FString& Comment, ENativeGameplayTagToken); operator FGameplayTag() const; FGameplayTag GetTag() const; };
#define UE_DECLARE_GAMEPLAY_TAG_EXTERN(TagName) extern FNativeGameplayTag TagName;
#define UE_DEFINE_GAMEPLAY_TAG_COMMENT(TagName, Tag, Comment) FNativeGameplayTag TagName(NAME_None, NAME_None, Tag, TEXT(Comment), ENativeGameplayTagToken::PRIVATE_USE_MACRO_INSTEAD);
#define UE_DEFINE_GAMEPLAY_TAG(TagName, Tag) FNativeGameplayTag TagName(NAME_None, NAME_None, Tag, TEXT(""), ENativeGameplayTagToken::PRIVATE_USE_MACRO_INSTEAD);

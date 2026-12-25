// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
struct FGameplayTag { UE_STUB_STRUCT(FGameplayTag) static FGameplayTag RequestGameplayTag(const FName&, bool = true); bool IsValid() const; FName GetTagName() const; FString ToString() const; bool MatchesTag(const FGameplayTag&) const; bool operator==(const FGameplayTag&) const; friend uint32 GetTypeHash(const FGameplayTag&); };
struct FGameplayTagContainer { UE_STUB_STRUCT(FGameplayTagContainer) FGameplayTagContainer(); explicit FGameplayTagContainer(const FGameplayTag&); void AddTag(const FGameplayTag&); bool RemoveTag(const FGameplayTag&, bool = false); bool HasTag(const FGameplayTag&) const; bool HasAny(const FGameplayTagContainer&) const; bool HasAll(const FGameplayTagContainer&) const; bool IsEmpty() const; int32 Num() const; void Reset(int32 = 0); void AppendTags(const FGameplayTagContainer&); };

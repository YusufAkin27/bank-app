// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
#include "UObject/SoftObjectPath.h"
struct FStreamableHandle { bool HasLoadCompleted() const; bool IsLoadingInProgress() const; bool IsActive() const; UObject* GetLoadedAsset() const; void GetLoadedAssets(TArray<UObject*>&) const; void ReleaseHandle(); void CancelHandle(); };
typedef TDelegate<void()> FStreamableDelegate;
struct FStreamableManager { TSharedPtr<FStreamableHandle> RequestAsyncLoad(TArray<FSoftObjectPath> Targets, FStreamableDelegate = FStreamableDelegate(), int32 Priority = 0, bool bManageActiveHandle = false); TSharedPtr<FStreamableHandle> RequestAsyncLoad(const FSoftObjectPath& Target, FStreamableDelegate = FStreamableDelegate(), int32 Priority = 0, bool bManageActiveHandle = false); UObject* LoadSynchronous(const FSoftObjectPath&); };

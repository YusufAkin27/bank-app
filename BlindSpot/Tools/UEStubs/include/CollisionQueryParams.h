// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
#include "Engine/EngineTypes.h"
#define SCENE_QUERY_STAT(QueryName) TEXT(#QueryName), TStatId()
#define SCENE_QUERY_STAT_ONLY(QueryName) TStatId()
struct FCollisionQueryParams
{
	FCollisionQueryParams(); FCollisionQueryParams(FName InTraceTag, bool bInTraceComplex = false, const AActor* IgnoreActor = nullptr); FCollisionQueryParams(FName InTraceTag, const TStatId& InStatId, bool bInTraceComplex = false, const AActor* IgnoreActor = nullptr);
	bool bTraceComplex; bool bFindInitialOverlaps; bool bReturnFaceIndex; bool bReturnPhysicalMaterial; bool bIgnoreBlocks; bool bIgnoreTouches; bool bSkipNarrowPhase; FName TraceTag; FName OwnerTag;
	void AddIgnoredActor(const AActor*); void AddIgnoredActor(const uint32); void AddIgnoredActors(const TArray<AActor*>&); void AddIgnoredActors(const TArray<const AActor*>&); void AddIgnoredActors(const TArray<TWeakObjectPtr<AActor>>&); void AddIgnoredComponent(const UPrimitiveComponent*); void AddIgnoredComponents(const TArray<UPrimitiveComponent*>&); void ClearIgnoredActors(); static FCollisionQueryParams DefaultQueryParam;
};
struct FCollisionResponseParams { FCollisionResponseParams(ECollisionResponse = ECR_Block); FCollisionResponseParams(const FCollisionResponseContainer&); static FCollisionResponseParams DefaultResponseParam; };
struct FCollisionObjectQueryParams { enum InitType { AllObjects, AllStaticObjects, AllDynamicObjects }; FCollisionObjectQueryParams(); FCollisionObjectQueryParams(ECollisionChannel); FCollisionObjectQueryParams(InitType); explicit FCollisionObjectQueryParams(int32); void AddObjectTypesToQuery(ECollisionChannel); void RemoveObjectTypesToQuery(ECollisionChannel); bool IsValid() const; static FCollisionObjectQueryParams DefaultObjectQueryParam; };

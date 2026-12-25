// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "AI/Navigation/NavigationTypes.h"
#include "GameFramework/Actor.h"
#include "NavFilters/NavigationQueryFilter.h"
#include "NavigationData.h"
class UNavigationPath;
class UNavigationSystemBase : public UObject { UE_STUB_CLASS(UNavigationSystemBase, UObject) };
namespace FNavigationSystem { template<class T> T* GetCurrent(const UWorld*) { return nullptr; } template<class T> T* GetCurrent(UWorld*) { return nullptr; } }
class UNavigationSystemV1 : public UNavigationSystemBase { UE_STUB_CLASS(UNavigationSystemV1, UNavigationSystemBase) static UNavigationSystemV1* GetCurrent(UWorld*); static const UNavigationSystemV1* GetCurrent(const UWorld*); static UNavigationSystemV1* GetNavigationSystem(UObject*); bool ProjectPointToNavigation(const FVector& Point, FNavLocation& OutLocation, const FVector& Extent = FVector::ZeroVector, const FNavAgentProperties* = nullptr, TSharedPtr<const struct FNavigationQueryFilter> = nullptr) const; bool GetRandomReachablePointInRadius(const FVector& Origin, float Radius, FNavLocation& ResultLocation, ANavigationData* = nullptr, TSharedPtr<const struct FNavigationQueryFilter> = nullptr) const; bool GetRandomPointInNavigableRadius(const FVector&, float, FNavLocation&, ANavigationData* = nullptr) const; static UNavigationPath* FindPathToLocationSynchronously(UObject* WorldContextObject, const FVector& PathStart, const FVector& PathEnd, AActor* PathfindingContext = nullptr, TSubclassOf<UNavigationQueryFilter> = nullptr); static bool K2_GetRandomReachablePointInRadius(UObject*, const FVector&, FVector&, float); };

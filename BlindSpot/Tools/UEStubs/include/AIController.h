// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "GameFramework/Controller.h"
#include "AITypes.h"
#include "Navigation/PathFollowingComponent.h"
#include "NavFilters/NavigationQueryFilter.h"
#include "Perception/AIPerceptionTypes.h"
class UAIPerceptionComponent; class UBrainComponent; class UBlackboardComponent;
class AAIController : public AController { UE_STUB_CLASS(AAIController, AController) uint32 bStopAILogicOnUnposses : 1; uint32 bWantsPlayerState : 1; uint32 bSetControlRotationFromPawnOrientation : 1; uint32 bAllowStrafe : 1; TObjectPtr<UBrainComponent> BrainComponent; TObjectPtr<UAIPerceptionComponent> PerceptionComponent;
	EPathFollowingRequestResult::Type MoveToActor(AActor* Goal, float AcceptanceRadius = -1, bool bStopOnOverlap = true, bool bUsePathfinding = true, bool bCanStrafe = true, TSubclassOf<UNavigationQueryFilter> = {}, bool bAllowPartialPath = true); EPathFollowingRequestResult::Type MoveToLocation(const FVector& Dest, float AcceptanceRadius = -1, bool bStopOnOverlap = true, bool bUsePathfinding = true, bool bProjectDestinationToNavigation = false, bool bCanStrafe = true, TSubclassOf<UNavigationQueryFilter> = {}, bool bAllowPartialPath = true); virtual void OnMoveCompleted(FAIRequestID RequestID, const FPathFollowingResult& Result); EPathFollowingStatus::Type GetMoveStatus() const; bool HasPartialPath() const; UPathFollowingComponent* GetPathFollowingComponent() const; UAIPerceptionComponent* GetAIPerceptionComponent(); void SetPerceptionComponent(UAIPerceptionComponent&); void SetFocalPoint(FVector, uint8 = 2); void SetFocus(AActor*, uint8 = 2); void ClearFocus(uint8); FVector GetFocalPoint() const; virtual void UpdateControlRotation(float, bool = true); virtual void Tick(float) override; };

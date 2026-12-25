// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "AITypes.h"
#include "Components/ActorComponent.h"
#include "AI/Navigation/NavigationTypes.h"
namespace EPathFollowingStatus { enum Type : int { Idle, Waiting, Paused, Moving }; } namespace EPathFollowingResult { enum Type : int { Success, Blocked, OffPath, Aborted, Skipped_DEPRECATED, Invalid }; }
struct FPathFollowingResult { EPathFollowingResult::Type Code; bool IsSuccess() const; bool IsInterrupted() const; bool IsFailure() const; };
class UPathFollowingComponent : public UActorComponent { UE_STUB_CLASS(UPathFollowingComponent, UActorComponent) EPathFollowingStatus::Type GetStatus() const; FVector GetCurrentTargetLocation() const; bool DidMoveReachGoal() const; void SetBlockDetection(float, float, int32); void SetBlockDetectionState(bool); };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/EngineTypes.h"
struct FMovementProperties { uint8 bCanCrouch : 1; uint8 bCanJump : 1; uint8 bCanWalk : 1; uint8 bCanSwim : 1; uint8 bCanFly : 1; };
struct FNavAgentProperties : FMovementProperties { float AgentRadius; float AgentHeight; float AgentStepHeight; float NavWalkingSearchHeightScale; static const FNavAgentProperties DefaultProperties; FNavAgentProperties(float = -1.f, float = -1.f); };
struct FNavLocation { FVector Location; uint64 NodeRef; FNavLocation(); explicit FNavLocation(const FVector&, uint64 = 0); bool HasNodeRef() const; };

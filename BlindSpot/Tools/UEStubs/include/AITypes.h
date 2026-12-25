// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/EngineTypes.h"
struct FAIRequestID { static const FAIRequestID AnyRequest, CurrentRequest, InvalidRequest; bool IsValid() const; bool operator==(const FAIRequestID&) const; uint32 GetID() const; };
namespace EPathFollowingRequestResult { enum Type : int { Failed, AlreadyAtGoal, RequestSuccessful }; }

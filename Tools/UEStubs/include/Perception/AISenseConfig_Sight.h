// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Perception/AISenseConfig.h"
#include "Perception/AISense_Sight.h"
class UAISenseConfig_Sight : public UAISenseConfig { UE_STUB_CLASS(UAISenseConfig_Sight, UAISenseConfig) TSubclassOf<UAISense_Sight> Implementation; float SightRadius; float LoseSightRadius; float PeripheralVisionAngleDegrees; FAISenseAffiliationFilter DetectionByAffiliation; float AutoSuccessRangeFromLastSeenLocation; float PointOfViewBackwardOffset; float NearClippingRadius; };

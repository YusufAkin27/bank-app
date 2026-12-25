// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "GameFramework/Actor.h"
class ULightComponent;
class ALight : public AActor { UE_STUB_CLASS(ALight, AActor) ULightComponent* GetLightComponent() const; void SetMobility(EComponentMobility::Type); void SetBrightness(float); void SetLightColor(FLinearColor); void SetEnabled(bool); private: TObjectPtr<ULightComponent> LightComponent; };

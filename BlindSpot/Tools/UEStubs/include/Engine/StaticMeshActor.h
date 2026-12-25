// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "GameFramework/Actor.h"
class UStaticMeshComponent;
class AStaticMeshActor : public AActor { UE_STUB_CLASS(AStaticMeshActor, AActor) UStaticMeshComponent* GetStaticMeshComponent() const; void SetMobility(EComponentMobility::Type InMobility); };

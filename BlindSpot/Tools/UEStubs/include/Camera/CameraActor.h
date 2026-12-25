// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "GameFramework/Actor.h"
class UCameraComponent;
class ACameraActor : public AActor { UE_STUB_CLASS(ACameraActor, AActor) UCameraComponent* GetCameraComponent() const; private: TObjectPtr<UCameraComponent> CameraComponent; };

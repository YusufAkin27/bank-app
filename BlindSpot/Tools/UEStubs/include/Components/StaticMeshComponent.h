// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/MeshComponent.h"
class UStaticMesh;
class UStaticMeshComponent : public UMeshComponent { UE_STUB_CLASS(UStaticMeshComponent, UMeshComponent) virtual bool SetStaticMesh(UStaticMesh*); UStaticMesh* GetStaticMesh() const; void SetForcedLodModel(int32); void GetLocalBounds(FVector&, FVector&) const; int32 MinLOD; private: TObjectPtr<UStaticMesh> StaticMesh; };

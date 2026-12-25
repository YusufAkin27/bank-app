// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/StreamableRenderAsset.h"
#include "Engine/EngineTypes.h"
class UStaticMeshSocket;
struct FStaticMaterial { TObjectPtr<UMaterialInterface> MaterialInterface; FName MaterialSlotName; };
class UStaticMesh : public UStreamableRenderAsset { UE_STUB_CLASS(UStaticMesh, UStreamableRenderAsset) FBox GetBoundingBox() const; FBoxSphereBounds GetBounds() const; UMaterialInterface* GetMaterial(int32) const; int32 GetMaterialIndex(FName) const; TArray<FStaticMaterial>& GetStaticMaterials(); const TArray<FStaticMaterial>& GetStaticMaterials() const; UStaticMeshSocket* FindSocket(FName) const; class UBodySetup* GetBodySetup() const; int32 GetNumLODs() const; };

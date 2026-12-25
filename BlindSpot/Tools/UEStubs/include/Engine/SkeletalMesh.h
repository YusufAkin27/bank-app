// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/StreamableRenderAsset.h"
#include "Engine/EngineTypes.h"
class USkeleton;
struct FSkeletalMaterial { TObjectPtr<UMaterialInterface> MaterialInterface; FName MaterialSlotName; };
class USkinnedAsset : public UStreamableRenderAsset { UE_STUB_CLASS(USkinnedAsset, UStreamableRenderAsset) };
class USkeletalMesh : public USkinnedAsset { UE_STUB_CLASS(USkeletalMesh, USkinnedAsset) int32 GetLODNum() const; const TArray<FSkeletalMaterial>& GetMaterials() const; TArray<FSkeletalMaterial>& GetMaterials(); USkeleton* GetSkeleton() const; const struct FReferenceSkeleton& GetRefSkeleton() const; FBoxSphereBounds GetBounds() const; FBoxSphereBounds GetImportedBounds() const; class UPhysicsAsset* GetPhysicsAsset() const; };

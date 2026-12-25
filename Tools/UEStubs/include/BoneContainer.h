// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
#include "BoneIndices.h"
class USkeleton;
struct FBoneContainer { bool IsValid() const; int32 GetNumBones() const; int32 GetCompactPoseNumBones() const; const FTransform& GetRefPoseTransform(const FCompactPoseBoneIndex&) const; int32 GetPoseBoneIndexForBoneName(const FName&) const; int32 GetParentBoneIndex(const int32) const; FCompactPoseBoneIndex GetParentBoneIndex(const FCompactPoseBoneIndex&) const; FCompactPoseBoneIndex MakeCompactPoseIndex(const FMeshPoseBoneIndex&) const; FMeshPoseBoneIndex MakeMeshPoseIndex(const FCompactPoseBoneIndex&) const; FCompactPoseBoneIndex GetCompactPoseIndexFromSkeletonIndex(const int32) const; USkeleton* GetSkeletonAsset() const; };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "BoneContainer.h"
struct FCompactPose { const FBoneContainer& GetBoneContainer() const; FTransform& operator[](const FCompactPoseBoneIndex&); const FTransform& operator[](const FCompactPoseBoneIndex&) const; void ResetToRefPose(); void ResetToAdditiveIdentity(); void NormalizeRotations(); int32 GetNumBones() const; bool IsValid() const; void CopyBonesFrom(const FCompactPose&); struct FRange { struct It { FCompactPoseBoneIndex operator*() const; void operator++(); bool operator!=(const It&) const; }; It begin() const; It end() const; }; FRange ForEachBoneIndex() const; void SetBoneContainer(const FBoneContainer*); };

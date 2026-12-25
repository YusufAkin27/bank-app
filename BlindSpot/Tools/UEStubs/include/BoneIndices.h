// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
template<class R, class W> struct FBoneIndexBase { constexpr FBoneIndexBase() : BoneIndex(INDEX_NONE) {} int32 GetInt() const { return BoneIndex; } bool IsRootBone() const { return BoneIndex == 0; } bool IsValid() const { return BoneIndex != INDEX_NONE; } explicit operator int32() const { return BoneIndex; } friend bool operator==(const R& A, const R& B) { return A.BoneIndex == B.BoneIndex; } R& operator++() { ++BoneIndex; return *static_cast<R*>(this); } protected: int32 BoneIndex; };
struct FCompactPoseBoneIndex : FBoneIndexBase<FCompactPoseBoneIndex, int32> { FCompactPoseBoneIndex() {} explicit constexpr FCompactPoseBoneIndex(int32 I) { BoneIndex = I; } };
struct FMeshPoseBoneIndex : FBoneIndexBase<FMeshPoseBoneIndex, int32> { FMeshPoseBoneIndex() {} explicit constexpr FMeshPoseBoneIndex(int32 I) { BoneIndex = I; } };
struct FSkeletonPoseBoneIndex : FBoneIndexBase<FSkeletonPoseBoneIndex, int32> { FSkeletonPoseBoneIndex() {} explicit constexpr FSkeletonPoseBoneIndex(int32 I) { BoneIndex = I; } };

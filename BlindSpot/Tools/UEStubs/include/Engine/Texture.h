// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/StreamableRenderAsset.h"
#include "PixelFormat.h"
enum TextureGroup : int { TEXTUREGROUP_World, TEXTUREGROUP_UI, TEXTUREGROUP_Pixels2D }; enum TextureFilter : int { TF_Nearest, TF_Bilinear, TF_Trilinear, TF_Default }; enum TextureAddress : int { TA_Wrap, TA_Clamp, TA_Mirror }; enum TextureMipGenSettings : int { TMGS_NoMipmaps }; enum { LOCK_READ_ONLY = 1, LOCK_READ_WRITE = 2 };
struct FByteBulkData { void* Lock(uint32 LockFlags); void Unlock() const; void* Realloc(int64); const void* LockReadOnly() const; int64 GetBulkDataSize() const; };
struct FTexture2DMipMap { FByteBulkData BulkData; uint16 SizeX; uint16 SizeY; uint16 SizeZ; };
template<class T> struct TIndirectArray { T& operator[](int32) { return *P; } const T& operator[](int32) const { return *P; } int32 Num() const { return 0; } T* P = nullptr; };
struct FTexturePlatformData { int32 SizeX; int32 SizeY; EPixelFormat PixelFormat; TIndirectArray<FTexture2DMipMap> Mips; };
class UTexture : public UStreamableRenderAsset { UE_STUB_CLASS(UTexture, UStreamableRenderAsset) uint8 SRGB : 1; TEnumAsByte<TextureGroup> LODGroup; TEnumAsByte<TextureFilter> Filter; int32 LODBias; virtual void UpdateResource(); void ReleaseResource(); virtual float GetSurfaceWidth() const; virtual float GetSurfaceHeight() const;
#if WITH_EDITORONLY_DATA
	TEnumAsByte<TextureMipGenSettings> MipGenSettings;
#endif
};

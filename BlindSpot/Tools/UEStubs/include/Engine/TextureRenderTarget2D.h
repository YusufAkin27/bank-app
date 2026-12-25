// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/TextureRenderTarget.h"
enum ETextureRenderTargetFormat : int { RTF_R8, RTF_RG8, RTF_RGBA8, RTF_RGBA8_SRGB, RTF_R16f, RTF_RG16f, RTF_RGBA16f, RTF_R32f, RTF_RG32f, RTF_RGBA32f, RTF_RGB10A2 };
class UTextureRenderTarget2D : public UTextureRenderTarget { UE_STUB_CLASS(UTextureRenderTarget2D, UTextureRenderTarget) int32 SizeX; int32 SizeY; FLinearColor ClearColor; TEnumAsByte<TextureAddress> AddressX; TEnumAsByte<TextureAddress> AddressY; uint8 bAutoGenerateMips : 1; TEnumAsByte<ETextureRenderTargetFormat> RenderTargetFormat; void InitAutoFormat(uint32, uint32); void InitCustomFormat(uint32, uint32, EPixelFormat, bool); void UpdateResourceImmediate(bool bClearRenderTarget = true); void ResizeTarget(uint32, uint32); };

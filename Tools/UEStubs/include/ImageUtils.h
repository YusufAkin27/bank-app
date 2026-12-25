// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
class UTexture2D; class UTextureRenderTarget2D;
class FImageUtils { public: static void ImageResize(int32 SrcWidth, int32 SrcHeight, const TArray<FColor>& SrcData, int32 DstWidth, int32 DstHeight, TArray<FColor>& DstData, bool bLinearSpace, bool bForceOpaqueOutput = true); static void ImageResize(int32, int32, const TArrayView<const FColor>&, int32, int32, const TArrayView<FColor>&, bool, bool = true); static void PNGCompressImageArray(int32, int32, TArrayView64<const FColor>, TArray64<uint8>&); static UTexture2D* ImportBufferAsTexture2D(const TArray<uint8>&); static UTexture2D* ImportBufferAsTexture2D(TArrayView64<const uint8>); static void ThumbnailCompressImageArray(int32, int32, const TArray<FColor>&, TArray<uint8>&); };

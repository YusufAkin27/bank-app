// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/Texture.h"
class UTexture2D : public UTexture { UE_STUB_CLASS(UTexture2D, UTexture) TEnumAsByte<TextureAddress> AddressX; TEnumAsByte<TextureAddress> AddressY; int32 GetSizeX() const; int32 GetSizeY() const; FTexturePlatformData* GetPlatformData(); const FTexturePlatformData* GetPlatformData() const; static UTexture2D* CreateTransient(int32 InSizeX, int32 InSizeY, EPixelFormat InFormat = PF_B8G8R8A8, const FName InName = NAME_None, TConstArrayView64<uint8> InImageData = TConstArrayView64<uint8>()); };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/EngineTypes.h"
struct FHitResult
{
	UE_STUB_STRUCT(FHitResult) FHitResult(); explicit FHitResult(EForceInit); explicit FHitResult(float InTime); explicit FHitResult(ENoInit); FHitResult(const FVector& Start, const FVector& End); FHitResult(AActor*, UPrimitiveComponent*, FVector const& HitLoc, FVector const& HitNorm);
	int32 FaceIndex; float Time; float Distance; FVector Location; FVector ImpactPoint; FVector Normal; FVector ImpactNormal; FVector TraceStart; FVector TraceEnd; float PenetrationDepth; int32 MyItem; int32 Item; uint8 ElementIndex; uint8 bBlockingHit : 1; uint8 bStartPenetrating : 1; TWeakObjectPtr<UPhysicalMaterial> PhysMaterial; TWeakObjectPtr<UPrimitiveComponent> Component; FName BoneName; FName MyBoneName;
	AActor* GetActor() const; UPrimitiveComponent* GetComponent() const; bool IsValidBlockingHit() const; void Reset(float = 1.f, bool = true); FString ToString() const;
};

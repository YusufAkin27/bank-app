// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/SceneComponent.h"
#include "Engine/Scene.h"
#include "ShowFlags.h"
enum class ESceneCapturePrimitiveRenderMode : uint8 { PRM_LegacySceneCapture, PRM_RenderScenePrimitives, PRM_UseShowOnlyList };
class USceneCaptureComponent : public USceneComponent { UE_STUB_CLASS(USceneCaptureComponent, USceneComponent) ESceneCapturePrimitiveRenderMode PrimitiveRenderMode; TEnumAsByte<ESceneCaptureSource> CaptureSource; uint8 bCaptureEveryFrame : 1; uint8 bCaptureOnMovement : 1; bool bAlwaysPersistRenderingState; TArray<TWeakObjectPtr<UPrimitiveComponent>> HiddenComponents; TArray<TObjectPtr<AActor>> HiddenActors; TArray<TWeakObjectPtr<UPrimitiveComponent>> ShowOnlyComponents; TArray<TObjectPtr<AActor>> ShowOnlyActors; float LODDistanceFactor; float MaxViewDistanceOverride; int32 CaptureSortPriority; FEngineShowFlags ShowFlags; void HideComponent(UPrimitiveComponent*); void HideActorComponents(AActor*, const bool = false); void ShowOnlyComponent(UPrimitiveComponent*); void ShowOnlyActorComponents(AActor*, const bool = false); void ClearShowOnlyComponents(); void ClearHiddenComponents(); };

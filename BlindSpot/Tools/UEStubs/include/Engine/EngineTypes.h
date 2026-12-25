// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "UObject/SoftObjectPtr.h"
#include "Engine/TimerHandle.h"
class AActor; class UPrimitiveComponent; class USceneComponent; class UPhysicalMaterial; class UMaterialInterface; class AController; class APawn;
enum ECollisionChannel : int { ECC_WorldStatic, ECC_WorldDynamic, ECC_Pawn, ECC_Visibility, ECC_Camera, ECC_PhysicsBody, ECC_Vehicle, ECC_Destructible, ECC_EngineTraceChannel1, ECC_GameTraceChannel1, ECC_GameTraceChannel2, ECC_GameTraceChannel3, ECC_MAX };
enum ECollisionResponse : int { ECR_Ignore, ECR_Overlap, ECR_Block, ECR_MAX };
namespace ECollisionEnabled { enum Type : int { NoCollision, QueryOnly, PhysicsOnly, QueryAndPhysics, ProbeOnly, QueryAndProbe }; }
enum ETickingGroup : int { TG_PrePhysics, TG_StartPhysics, TG_DuringPhysics, TG_EndPhysics, TG_PostPhysics, TG_PostUpdateWork, TG_LastDemotable, TG_NewlySpawned, TG_MAX };
enum EPhysicalSurface : int { SurfaceType_Default, SurfaceType1, SurfaceType2, SurfaceType3, SurfaceType4, SurfaceType5, SurfaceType6, SurfaceType7, SurfaceType8, SurfaceType9, SurfaceType10, SurfaceType_Max = 63 };
enum class ETeleportType : uint8 { None, TeleportPhysics, ResetPhysics };
namespace EComponentMobility { enum Type : int { Static, Stationary, Movable }; }
namespace EEndPlayReason { enum Type : int { Destroyed, LevelTransition, EndPlayInEditor, RemovedFromWorld, Quit }; }
namespace EAutoReceiveInput { enum Type : int { Disabled, Player0 }; }
enum class EAttachmentRule : uint8 { KeepRelative, KeepWorld, SnapToTarget }; enum class EDetachmentRule : uint8 { KeepRelative, KeepWorld };
enum EMovementMode : int { MOVE_None, MOVE_Walking, MOVE_NavWalking, MOVE_Falling, MOVE_Swimming, MOVE_Flying, MOVE_Custom, MOVE_MAX };
enum class ESpawnActorCollisionHandlingMethod : uint8 { Undefined, AlwaysSpawn, AdjustIfPossibleButAlwaysSpawn, AdjustIfPossibleButDontSpawnIfColliding, DontSpawnIfColliding };
enum class EUpdateTransformFlags : int32 { None = 0 };
struct FAttachmentTransformRules { FAttachmentTransformRules(EAttachmentRule, bool); FAttachmentTransformRules(EAttachmentRule, EAttachmentRule, EAttachmentRule, bool); static FAttachmentTransformRules KeepRelativeTransform; static FAttachmentTransformRules KeepWorldTransform; static FAttachmentTransformRules SnapToTargetNotIncludingScale; static FAttachmentTransformRules SnapToTargetIncludingScale; };
struct FDetachmentTransformRules { FDetachmentTransformRules(EDetachmentRule, bool); static FDetachmentTransformRules KeepRelativeTransform; static FDetachmentTransformRules KeepWorldTransform; };
struct FCollisionResponseContainer { FCollisionResponseContainer(); explicit FCollisionResponseContainer(ECollisionResponse); bool SetResponse(ECollisionChannel, ECollisionResponse); };
struct FTickFunction { TEnumAsByte<ETickingGroup> TickGroup; TEnumAsByte<ETickingGroup> EndTickGroup; uint8 bTickEvenWhenPaused : 1; uint8 bCanEverTick : 1; uint8 bStartWithTickEnabled : 1; uint8 bAllowTickOnDedicatedServer : 1; float TickInterval; void SetTickFunctionEnable(bool); bool IsTickFunctionEnabled() const; void AddPrerequisite(UObject*, FTickFunction&); void RemovePrerequisite(UObject*, FTickFunction&); void RegisterTickFunction(class ULevel*); };
struct FActorTickFunction : FTickFunction {}; struct FActorComponentTickFunction : FTickFunction {};
struct FLightingChannels { uint8 bChannel0 : 1; uint8 bChannel1 : 1; uint8 bChannel2 : 1; };

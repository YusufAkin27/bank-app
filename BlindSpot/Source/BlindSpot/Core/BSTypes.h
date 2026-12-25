// Shared types. Owned by the integrator: do not edit from a feature module.
#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "Engine/HitResult.h"
#include "BSTypes.generated.h"

class APawn;
class AActor;
class UStaticMesh;
class USoundBase;
class UTexture2D;

UENUM(BlueprintType)
enum class EBSSurface : uint8 { Default, Concrete, Tile, Wood, Metal, Water, Mud, Glass, Fabric, Dirt };

UENUM(BlueprintType)
enum class EBSNoiseType : uint8 { Footstep, Run, Door, DoorSlam, ObjectImpact, GlassBreak, Voice, Machine, Distraction };

UENUM(BlueprintType)
enum class EBSCreatureState : uint8 { Idle, Patrol, Observe, Investigate, Stalk, Search, Chase, Attack, InspectHidingSpot, Retreat, Disappear };

/** 0-20, 20-40, 40-60, 60-80, 80-100. */
UENUM(BlueprintType)
enum class EBSTensionBand : uint8 { Silence, Uncertain, Suspicious, Manifest, Danger };

UENUM(BlueprintType)
enum class EBSInteractionType : uint8 { Press, Hold, Drag };

UENUM(BlueprintType)
enum class EBSItemCategory : uint8 { Tool, Key, Fuse, Battery, Medicine, Document, Tape, Photo, MapPiece, KeyCard, Throwable };

UENUM(BlueprintType)
enum class EBSFlickerMode : uint8 { Steady, Faulty, Irregular, Broken };

UENUM(BlueprintType)
enum class EBSEnding : uint8 { None, Oblivion, Truth, Loop, Witness };

UENUM(BlueprintType)
enum class EBSHidingType : uint8 { Locker, UnderBed, BehindDoor };

UENUM(BlueprintType)
enum class EBSSoundBus : uint8 { Music, Dialogue, Ambience, Effects, UI };

USTRUCT(BlueprintType)
struct FBSNoiseEvent
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly, Category = "BlindSpot") FVector Location = FVector::ZeroVector;
	/** 0..1 */
	UPROPERTY(BlueprintReadOnly, Category = "BlindSpot") float Loudness = 0.f;
	/** Audible radius in cm before occlusion. */
	UPROPERTY(BlueprintReadOnly, Category = "BlindSpot") float Radius = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "BlindSpot") EBSNoiseType Type = EBSNoiseType::Footstep;
	UPROPERTY(BlueprintReadOnly, Category = "BlindSpot") TWeakObjectPtr<AActor> Source;
	UPROPERTY(BlueprintReadOnly, Category = "BlindSpot") float WorldTime = 0.f;
};

/** Row of /Game/BlindSpot/Data/DT_Items (Data/Tables/DT_Items.csv). Names and texts are string keys. */
USTRUCT(BlueprintType)
struct FBSItemRow : public FTableRowBase
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") FName NameKey;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") FName DescriptionKey;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") EBSItemCategory Category = EBSItemCategory::Tool;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") int32 MaxStack = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") TSoftObjectPtr<UStaticMesh> Mesh;
	/** Text readable on the front / back while inspecting; None when blank. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") FName FrontTextKey;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") FName BackTextKey;
};

/** Row of DT_Documents. */
USTRUCT(BlueprintType)
struct FBSDocumentRow : public FTableRowBase
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Document") FName TitleKey;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Document") FName BodyKey;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Document") bool bKeyDocument = false;
	/** Reality Stability removed on first read. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Document") float RealityCost = 0.f;
};

/** Row of DT_AudioCues. */
USTRUCT(BlueprintType)
struct FBSAudioCueRow : public FTableRowBase
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") TArray<TSoftObjectPtr<USoundBase>> Sounds;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") EBSSoundBus Bus = EBSSoundBus::Effects;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") float Volume = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") float PitchMin = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") float PitchMax = 1.f;
	/** 0 = 2D. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") float FalloffDistance = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") bool bLoop = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") bool bOcclusion = true;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") FName SubtitleKey;
};

/** Row of DT_HorrorEvents. */
USTRUCT(BlueprintType)
struct FBSHorrorEventRow : public FTableRowBase
{
	GENERATED_BODY()
	/** UBSHorrorEvent subclass name without prefix, e.g. BSHorrorEvent_Sound. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Horror") FName EventClass;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Horror") float MinTension = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Horror") float MaxTension = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Horror") float Weight = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Horror") float Cooldown = 240.f;
	/** 0 = unlimited. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Horror") int32 MaxOccurrences = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Horror") float TensionDelta = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Horror") float RealityCost = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Horror") float MaxReality = 100.f;
	/** Empty = any area. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Horror") TArray<FName> Areas;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Horror") FName RequiredFlag;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Horror") FName BlockingFlag;
	/** Free-form arguments read by the event class ("Cue=Knock;Distance=800"). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Horror") FString Params;
};

/** Serialized state of one world actor. */
USTRUCT(BlueprintType)
struct FBSActorState
{
	GENERATED_BODY()
	UPROPERTY(SaveGame) TMap<FName, FString> Values;
};

/** Story flags used by more than one module. */
namespace BSFlags
{
	inline const FName CarStopped(TEXT("Demo.CarStopped"));
	inline const FName LeftCar(TEXT("Demo.LeftCar"));
	inline const FName HasFlashlight(TEXT("Demo.HasFlashlight"));
	inline const FName ForestFigureSeen(TEXT("Demo.ForestFigureSeen"));
	inline const FName GateReached(TEXT("Demo.GateReached"));
	inline const FName BoothSearched(TEXT("Demo.BoothSearched"));
	inline const FName WindowFigureSeen(TEXT("Demo.WindowFigureSeen"));
	inline const FName EnteredHospital(TEXT("Demo.EnteredHospital"));
	inline const FName RegisterRead(TEXT("Demo.RegisterRead"));
	inline const FName CameraReveal(TEXT("Demo.CameraReveal"));
	inline const FName PowerLost(TEXT("Demo.PowerLost"));
	inline const FName PowerRestored(TEXT("Demo.PowerRestored"));
	inline const FName ChaseStarted(TEXT("Demo.ChaseStarted"));
	inline const FName ChaseSurvived(TEXT("Demo.ChaseSurvived"));
	inline const FName CorridorChanged(TEXT("Demo.CorridorChanged"));
	inline const FName PhotoFound(TEXT("Demo.PhotoFound"));
	inline const FName DemoComplete(TEXT("Demo.Complete"));
}

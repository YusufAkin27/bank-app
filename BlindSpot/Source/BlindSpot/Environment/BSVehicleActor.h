#pragma once

#include "CoreMinimal.h"
#include "Core/Logic/DoorModel.h"
#include "Interaction/BSInteractableActor.h"
#include "Math/InterpCurve.h"
#include "BSVehicleActor.generated.h"

class UAudioComponent;
class UBoxComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class USpotLightComponent;
class UStaticMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FBSVehicleEvent);

/**
 * Aras's car. Placed where it finally stands; with bDriveIn it starts further back with the player in the driver's seat
 * and drives in by itself. +X is the front, the origin lies on the ground at the centre, left hand drive (-Y).
 *
 * Part conventions: door and trunk lid have their origin at the hinge and extend towards -X; steering wheel, wipers and
 * needle turn about their local X axis, which points to the front of the car. A socket on the body mesh named like the
 * part (Seat, SteeringWheel, Wiper_L, Wiper_R, SpeedNeedle, Door, Trunk, Headlight_L, Headlight_R, Radio) replaces the offset.
 */
UCLASS()
class BLINDSPOT_API ABSVehicleActor : public ABSInteractableActor
{
	GENERATED_BODY()

public:
	ABSVehicleActor();

	/** Body with cabin. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> Mesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") bool bDriveIn = false;

	UPROPERTY(EditAnywhere, Category = "BlindSpot|Parts") TSoftObjectPtr<UStaticMesh> WindshieldMesh;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Parts") TSoftObjectPtr<UStaticMesh> SteeringWheelMesh;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Parts") TSoftObjectPtr<UStaticMesh> WiperMesh;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Parts") TSoftObjectPtr<UStaticMesh> NeedleMesh;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Parts") TSoftObjectPtr<UStaticMesh> DoorMesh;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Parts") TSoftObjectPtr<UStaticMesh> TrunkMesh;

	/** Eye point of the driver. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Layout") FVector SeatOffset = FVector(-18.0, -37.0, 116.0);
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Layout") FVector SteeringWheelOffset = FVector(32.0, -37.0, 86.0);
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Layout") FRotator SteeringWheelRotation = FRotator(-24.0, 0.0, 0.0);
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Layout") FVector WiperLeftOffset = FVector(84.0, -46.0, 94.0);
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Layout") FVector WiperRightOffset = FVector(84.0, 12.0, 94.0);
	/** Turns local X onto the windshield's normal. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Layout") FRotator WiperRotation = FRotator(58.0, 0.0, 0.0);
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Layout") FVector NeedleOffset = FVector(52.0, -37.0, 92.0);
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Layout") FRotator NeedleRotation = FRotator(-12.0, 0.0, 0.0);
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Layout") FVector DoorOffset = FVector(62.0, -82.0, 30.0);
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Layout") FVector TrunkOffset = FVector(-128.0, 0.0, 92.0);
	/** Right headlight; the left one is mirrored. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Layout") FVector HeadlightOffset = FVector(212.0, 58.0, 62.0);
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Layout") FVector RadioOffset = FVector(52.0, 0.0, 78.0);
	/** Floor point beside the driver's door. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Layout") FVector ExitOffset = FVector(-10.0, -140.0, 0.0);

	UPROPERTY(EditAnywhere, Category = "BlindSpot|Drive", meta = (Units = "cm")) float DriveDistance = 22000.f;
	/** Way points in the frame of the final position, first = start. Empty = straight approach of DriveDistance. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Drive") TArray<FVector> PathPoints;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Drive") float CruiseKmh = 42.f;
	/** cm/s2 */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Drive") float BrakeDeceleration = 330.f;
	/** Begin by itself as soon as there is a player; otherwise wait for StartDrive. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Drive") bool bAutoStart = true;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Equipment", meta = (Units = "s")) float WiperPeriod = 1.35f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Equipment", meta = (Units = "deg")) float WiperSweep = 92.f;
	/** Needle angles at 0 and at MaxDialKmh. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Equipment") float NeedleMinAngle = -120.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Equipment") float NeedleMaxAngle = 120.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Equipment") float MaxDialKmh = 180.f;
	/** The default is matched to the exposure of the map, any other value is used as it is. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Equipment", meta = (Units = "lm")) float HeadlightLumens = 1400.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Equipment") float HeadlightTemperature = 3100.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Equipment") bool bHeadlightsOn = true;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Equipment") FName RadioCue = TEXT("Vo_RadioNews");

	/** The car stands; story flag Demo.CarStopped is set. */
	UPROPERTY(BlueprintAssignable, Category = "BlindSpot") FBSVehicleEvent OnStopped;
	/** The player got out; story flag Demo.LeftCar is set. */
	UPROPERTY(BlueprintAssignable, Category = "BlindSpot") FBSVehicleEvent OnPlayerLeft;
	UPROPERTY(BlueprintAssignable, Category = "BlindSpot") FBSVehicleEvent OnTrunkOpened;

	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void StartDrive();
	UFUNCTION(BlueprintPure, Category = "BlindSpot") bool IsDriving() const { return Phase == EPhase::Driving; }
	UFUNCTION(BlueprintPure, Category = "BlindSpot") float GetSpeedKmh() const { return Speed * 0.036f; }
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void SetRadio(bool bOn);
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void SetWipers(bool bOn);
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void SetHeadlights(bool bOn);
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void OpenTrunk();

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool CanInteract_Implementation(APawn* InstigatorPawn) const override;
	virtual void BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit) override;
	virtual bool GetHandTarget_Implementation(FTransform& OutTransform) const override;
	virtual void CaptureState_Implementation(FBSActorState& OutState) const override;
	virtual void RestoreState_Implementation(const FBSActorState& State) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual FName ResolvePromptKey(const APawn* InstigatorPawn) const override;

private:
	enum class EPhase : uint8 { Parked, Waiting, Driving, Stopped };
	enum class EZone : uint8 { None, Door, Trunk, Radio };

	EZone ResolveZone(const APawn* User) const;
	bool IsPlayerSeated(const APawn* User) const;
	/** Socket of the body mesh, else the given offset and rotation. */
	FTransform PartTransform(FName Socket, const FVector& Offset, const FRotator& Rotation = FRotator::ZeroRotator) const;
	void BuildPath();
	/** Place and heading on the path, in world space, after Distance cm. */
	FTransform EvaluatePath(float Distance) const;
	void FollowGround(FTransform& Place, float DeltaSeconds);
	void TryStartDrive();
	void UpdateDrive(float DeltaSeconds);
	void FinishDrive();
	void UpdateWipers(float DeltaSeconds);
	void UpdateInstruments(float DeltaSeconds);
	void UpdateBody(float DeltaSeconds);
	void LeaveCar(APawn* User);
	void CloseDoor();
	void ApplyTrunk();
	void GatherTrunkContents();
	void SetTrunkContentsReachable(bool bReachable);
	void StopEngine(float FadeSeconds);
	void RefreshTick();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> SceneRoot;
	/** Everything that sways on the springs. */
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> BodyRoot;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> BodyComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> WindshieldComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> WheelComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> WiperLeft;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> WiperRight;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> NeedleComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> DoorComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> TrunkComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> SeatPoint;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UBoxComponent> DoorZone;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UBoxComponent> TrunkZone;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UBoxComponent> RadioZone;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USpotLightComponent> HeadlightLeft;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USpotLightComponent> HeadlightRight;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UPointLightComponent> DashLight;

	/** Every material with a scalar "WiperPhase". */
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> WiperMaterials;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> ClearMaterials;
	UPROPERTY(Transient) TArray<TObjectPtr<AActor>> TrunkContents;

	BSLogic::FDoorModel DoorModel;
	BSLogic::FDoorModel TrunkModel;
	FInterpCurveVector Path;
	/** Distance travelled at evenly spaced curve parameters. */
	TArray<float> PathLengths;
	FTransform FinalTransform;
	FTransform WiperLeftBase;
	FTransform WiperRightBase;
	FTransform WheelBase;
	FTransform NeedleBase;
	TWeakObjectPtr<UAudioComponent> EngineSound;
	TWeakObjectPtr<UAudioComponent> RadioSound;
	FTimerHandle StartTimer;
	FTimerHandle DoorTimer;
	EPhase Phase = EPhase::Parked;
	float PathLength = 0.f;
	float Travelled = 0.f;
	/** cm/s */
	float Speed = 0.f;
	float Acceleration = 0.f;
	float EngineBaseVolume = 1.f;
	float NeedleSpeed = 0.f;
	float SteerAngle = 0.f;
	float WiperPhase = 0.f;
	float GroundHeight = 0.f;
	float GroundPitch = 0.f;
	float BodyPitch = 0.f;
	float RoadTime = 0.f;
	bool bGroundValid = false;
	bool bWipersOn = false;
	bool bRadioOn = false;
	bool bPlayerLeft = false;
};

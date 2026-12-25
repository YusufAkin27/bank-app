#pragma once

#include "CoreMinimal.h"
#include "Core/Logic/DoorModel.h"
#include "Interaction/BSInteractableActor.h"
#include "BSElevatorActor.generated.h"

class UBoxComponent;
class UPointLightComponent;
class UStaticMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FBSElevatorArrived, int32, Floor);

/**
 * Lift with sliding doors at the cabin and at every landing. Origin: centre of the cabin floor at the lowest landing,
 * the doorway looks to +Y. Without power the doors stay where they are; the buttons only click.
 * Tag HT_Elevator: a horror event may call Haunt() to have it arrive empty.
 */
UCLASS()
class BLINDSPOT_API ABSElevatorActor : public ABSInteractableActor
{
	GENERATED_BODY()

public:
	ABSElevatorActor();

	/** Cabin without doors, origin at the centre of its floor. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> Mesh;
	/** One door panel: origin at the bottom of its closing edge, extending to +X. The other side is mirrored by rotation. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> DoorMesh;
	/** Scissor gate in place of the two panels: origin at the bottom of the fixed jamb, closed width (2 x PanelWidth) along +X. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> GateMesh;
	/** Width of the folded gate relative to the closed one. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Elevator", meta = (ClampMin = "0.05", ClampMax = "1")) float GateFoldedScale = 0.16f;
	/** Call button, front towards +Y. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> ButtonMesh;
	/** None = always powered. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName Circuit = TEXT("Main");
	/** Heights of the landings above the actor, ascending. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TArray<float> FloorHeights = { 0.f };
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") int32 StartFloor = 0;

	/** Width, depth and height of the cabin. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Elevator") FVector CabinSize = FVector(170.0, 220.0, 225.0);
	/** Travel of one panel. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Elevator", meta = (Units = "cm")) float PanelWidth = 55.f;
	/** Distance between the cabin's doors and the landing's. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Elevator", meta = (Units = "cm")) float DoorGap = 14.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Elevator") float DoorSpeed = 42.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Elevator", meta = (Units = "s")) float HoldOpenSeconds = 6.f;
	/** cm/s. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Elevator") float TravelSpeed = 85.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Elevator") float TravelAcceleration = 45.f;
	/** Relative to a landing. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Elevator") FVector CallButtonOffset = FVector(88.0, 128.0, 112.0);
	/** Relative to the cabin floor; faces the doorway's opposite. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Elevator") FVector CabinButtonOffset = FVector(74.0, 98.0, 118.0);
	/** The default is matched to the exposure of the map, any other value is used as it is. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Elevator") float CabinLumens = 260.f;

	UPROPERTY(BlueprintAssignable, Category = "BlindSpot") FBSElevatorArrived OnArrived;

	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void CallToFloor(int32 Floor);
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void OpenDoors();
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void CloseDoors();
	/** Bell and doors although nobody called. Works without power. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void Haunt();
	UFUNCTION(BlueprintPure, Category = "BlindSpot") int32 GetCurrentFloor() const { return CurrentFloor; }
	UFUNCTION(BlueprintPure, Category = "BlindSpot") bool IsMoving() const { return bMoving; }
	UFUNCTION(BlueprintPure, Category = "BlindSpot") bool IsPlayerInside() const;

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool CanInteract_Implementation(APawn* InstigatorPawn) const override;
	virtual void BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit) override;
	virtual bool GetHandTarget_Implementation(FTransform& OutTransform) const override;
	virtual void CaptureState_Implementation(FBSActorState& OutState) const override;
	virtual void RestoreState_Implementation(const FBSActorState& State) override;

protected:
	virtual void BeginPlay() override;
	virtual FName ResolvePromptKey(const APawn* InstigatorPawn) const override;

private:
	struct FLanding
	{
		TWeakObjectPtr<UStaticMeshComponent> Left;
		TWeakObjectPtr<UStaticMeshComponent> Right;
	};

	UFUNCTION()
	void HandleCircuitChanged(FName ChangedCircuit, bool bPowered);
	void PlaceAtStart();
	void ApplyCabinLight();
	bool HasGate() const { return !GateMesh.IsNull(); }
	void PlaceDoors(UStaticMeshComponent* Left, UStaticMeshComponent* Right, const FVector& Center, double Travel) const;
	bool IsPowered() const;
	void ApplyPower();
	UStaticMeshComponent* AddRuntimeMesh(const TSoftObjectPtr<UStaticMesh>& Asset, const FVector& Location, const FRotator& Rotation, bool bCollide);
	UBoxComponent* AddButtonZone(USceneComponent* Parent, const FVector& Location);
	void StartMoving(int32 Floor);
	void Arrive();
	void ApplyDoors();
	void ApplyCabin(float Height);
	bool IsDoorwayBlocked() const;
	/** 0 .. floors-1 = call button of that landing, floors = panel in the cabin, INDEX_NONE = none aimed at. */
	int32 AimedButton(const APawn* User) const;

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> SceneRoot;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> Cabin;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> LeftDoor;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> RightDoor;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> CabinButton;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UPointLightComponent> CabinLight;
	UPROPERTY(Transient) TArray<TObjectPtr<UBoxComponent>> ButtonZones;
	TArray<FLanding> Landings;
	BSLogic::FDoorModel Doors;
	FTimerHandle CloseTimer;
	float CabinHeight = 0.f;
	float Speed = 0.f;
	int32 CurrentFloor = 0;
	/** INDEX_NONE = no journey pending. */
	int32 TargetFloor = INDEX_NONE;
	bool bMoving = false;
	bool bHaunted = false;
};

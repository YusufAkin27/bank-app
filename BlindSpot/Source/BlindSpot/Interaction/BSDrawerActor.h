#pragma once

#include "CoreMinimal.h"
#include "Core/Logic/DoorModel.h"
#include "Interaction/BSInteractableActor.h"
#include "BSDrawerActor.generated.h"

class UStaticMeshComponent;

/**
 * Sliding drawer. Interactables lying in it at level start travel along.
 * With FrontDoorMesh it is a morgue compartment: the first press opens the hinged door, then the tray can be pulled.
 * Pushing the tray home closes the door again.
 */
UCLASS()
class BLINDSPOT_API ABSDrawerActor : public ABSInteractableActor
{
	GENERATED_BODY()

public:
	ABSDrawerActor();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> BodyMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> DrawerMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot", meta = (Units = "cm")) float TravelCm = 32.f;
	/** Opening direction in the actor's frame; furniture faces +Y. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Drawer") FVector SlideAxis = FVector(0.0, 1.0, 0.0);
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Drawer") FVector DrawerOffset = FVector::ZeroVector;
	/** Centimetres per second added for one unit of look input. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Drawer") float DragGain = 7.f;

	/** Hinge at its origin, leaf along +X. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot|Tray") TSoftObjectPtr<UStaticMesh> FrontDoorMesh;
	/** Hinge in the actor's frame; zero = front lower corner of the body mesh. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Tray") FVector FrontDoorHinge = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Tray", meta = (Units = "deg")) float FrontDoorAngle = 115.f;
	/** 0 = closed, 1 = pulled out completely; the front door is open when above zero. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot|Drawer", meta = (ClampMin = "0", ClampMax = "1")) float StartOpen01 = 0.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Drawer") FName SlideCue = TEXT("Drawer");
	/** Sound of the end stops. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Drawer") EBSSurface Surface = EBSSurface::Wood;

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit) override;
	virtual void DragInteract_Implementation(APawn* InstigatorPawn, FVector2D LookDelta, float DeltaTime) override;
	virtual void EndInteract_Implementation(APawn* InstigatorPawn) override;
	virtual EBSInteractionType GetInteractionType_Implementation() const override;
	virtual bool GetHandTarget_Implementation(FTransform& OutTransform) const override;
	virtual void CaptureState_Implementation(FBSActorState& OutState) const override;
	virtual void RestoreState_Implementation(const FBSActorState& State) override;

protected:
	virtual void BeginPlay() override;
	virtual FName ResolvePromptKey(const APawn* InstigatorPawn) const override;

private:
	bool HasFrontDoor() const { return !FrontDoorMesh.IsNull(); }
	bool IsFrontDoorOpen() const;
	void DriveFrontDoor(bool bOpen);
	void CloseFrontDoor();
	/** Only long trays are stopped by people; a short drawer slides past. */
	bool IsPawnInTheWay() const;
	void ConfigureModel();
	void PlaceAtStart();
	void ApplyTravel();
	void AttachContents();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> SceneRoot;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> BodyComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> DrawerComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> FrontDoorComponent;

	BSLogic::FDoorModel Model;
	BSLogic::FDoorModel FrontDoor;
	FTimerHandle FrontDoorTimer;
	float DragAmount = 0.f;
	double DragStartTime = 0.0;
	double NextSoundTime = 0.0;
	bool bDragging = false;
	bool bAimedAtFrontDoor = false;
};

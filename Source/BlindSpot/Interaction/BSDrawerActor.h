#pragma once

#include "CoreMinimal.h"
#include "Core/Logic/DoorModel.h"
#include "Interaction/BSInteractableActor.h"
#include "BSDrawerActor.generated.h"

class UStaticMeshComponent;

/** Sliding drawer. Interactables lying in it at level start travel along. */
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
	void ConfigureModel();
	void ApplyTravel();
	void AttachContents();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> SceneRoot;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> BodyComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> DrawerComponent;

	BSLogic::FDoorModel Model;
	float DragAmount = 0.f;
	double DragStartTime = 0.0;
	double NextSoundTime = 0.0;
	bool bDragging = false;
};

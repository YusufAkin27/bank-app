#pragma once

#include "CoreMinimal.h"
#include "Core/Logic/DoorModel.h"
#include "Interaction/BSInteractableActor.h"
#include "BSHidingSpot.generated.h"

class ABSHidingSpot;
class ABSPlayerCharacter;
class UBoxComponent;
class UStaticMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FBSHidingChanged, ABSHidingSpot*, Spot, bool, bOccupied);

/**
 * Locker, wardrobe with two doors, bed or the space behind a door. Faces +Y. The spot supplies the places and the locker door; the player
 * character moves its own body and camera between GetApproachTransform, GetHideViewTransform and GetExitTransform.
 */
UCLASS()
class BLINDSPOT_API ABSHidingSpot : public ABSInteractableActor
{
	GENERATED_BODY()

public:
	ABSHidingSpot();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") EBSHidingType HidingType = EBSHidingType::Locker;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> Mesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> DoorMesh;

	/** Wardrobe: second leaf, hinge at its origin, leaf along -X. Looks out through the gap between the leaves. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> DoorMeshRight;
	/** Two doors with one mesh: the right leaf is DoorMesh mirrored. Implied by DoorMeshRight. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") bool bDoubleDoor = false;
	/** Hinge of the (left) door; the right one is mirrored about the middle. Zero = front corner of the mesh. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Hiding") FVector DoorHinge = FVector::ZeroVector;
	/** How far two doors stay ajar while somebody hides behind them. The slit is 2 x leaf x (1 - cos): 16 degrees give 4-5 cm. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Hiding", meta = (Units = "deg")) float GapAngle = 16.f;
	/** None = Locker_Open / Locker_Close, with two doors Door_Open / Door_Close. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Hiding") FName OpenCue;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Hiding") FName CloseCue;

	/** Eye position in the actor's frame; zero = from the type and the mesh size. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Hiding") FVector EyeOffset = FVector::ZeroVector;
	/** Floor point in front of the spot; zero = from the mesh size. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Hiding") FVector ExitOffset = FVector::ZeroVector;
	/** Eye movement at full peek, in the actor's frame. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Hiding") FVector PeekOffset = FVector::ZeroVector;
	/** Largest head turn away from the outward direction while hidden. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Hiding", meta = (Units = "deg")) float ViewYawLimit = 55.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Hiding", meta = (Units = "deg")) float ViewPitchLimit = 30.f;
	/** Time the player needs to get in or out. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Hiding", meta = (Units = "s")) float TransitionSeconds = 0.75f;

	UPROPERTY(BlueprintAssignable, Category = "BlindSpot") FBSHidingChanged OnOccupiedChanged;

	/** Called by the player character when it starts to get in or out. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void Enter(ABSPlayerCharacter* Player);
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void Exit(ABSPlayerCharacter* Player);
	UFUNCTION(BlueprintPure, Category = "BlindSpot") bool IsOccupied() const { return Occupant.IsValid(); }

	/** Floor point where the creature stands to check the spot, facing it. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot") FTransform GetInspectTransform() const;
	/** Floor point in front of the spot, facing it: start of the way in. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot") FTransform GetApproachTransform() const;
	/** Free floor point outside, facing away from the spot. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot") FTransform GetExitTransform() const;
	/** Eye transform while hidden, including the current peek. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot") FTransform GetHideViewTransform() const;

	/** 0 = drawn back, 1 = leaning out. A peeking player can be seen more easily. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void SetPeek(float NewPeek01);
	UFUNCTION(BlueprintPure, Category = "BlindSpot") float GetPeek() const { return Peek; }
	/** The creature learns from spots that were used often. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot") int32 GetTimesUsed() const { return TimesUsed; }
	/** Tear the locker open: the creature found the player. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void ForceOpen();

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
	bool HasTwoDoors() const { return bDoubleDoor || !DoorMeshRight.IsNull(); }
	FName ResolveCue(bool bOpening) const;
	FBox GetLocalBounds() const;
	FVector ResolveEye() const;
	FVector ResolveExit() const;
	FVector ResolvePeek() const;
	void ConfigureDoor();
	void ApplyDoor();
	void SwingDoor(float Angle, float Speed);
	void CloseDoorBehindPlayer();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> SceneRoot;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> MeshComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> DoorComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> RightDoorComponent;
	/** Target for the interaction sweep when the furniture is a separate actor. */
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UBoxComponent> UseZone;

	BSLogic::FDoorModel DoorModel;
	TWeakObjectPtr<ABSPlayerCharacter> Occupant;
	FTimerHandle DoorTimer;
	float Peek = 0.f;
	int32 TimesUsed = 0;
	bool bClosing = false;
};

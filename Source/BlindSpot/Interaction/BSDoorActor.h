#pragma once

#include "CoreMinimal.h"
#include "Core/Logic/DoorModel.h"
#include "Interaction/BSInteractableActor.h"
#include "BSDoorActor.generated.h"

class ABSDoorActor;
class UAudioComponent;
class UBoxComponent;
class UCameraComponent;
class UMaterialInterface;
class UStaticMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FBSDoorStateChanged, ABSDoorActor*, Door, bool, bOpen);

/**
 * Hinged door. Local frame: hinge at the origin, leaf along +X, positive MaxAngle opens towards +Y, negative towards -Y.
 * Dragging pushes the leaf along its arc, a tap opens or closes it gently, a tap while running shoves it.
 * Crouching at the handle of a closed door looks through the keyhole while the key is held.
 */
UCLASS()
class BLINDSPOT_API ABSDoorActor : public ABSInteractableActor
{
	GENERATED_BODY()

public:
	ABSDoorActor();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> FrameMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> LeafMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> HandleMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") bool bLocked = false;
	/** Item that unlocks the door. None on a locked door means only a script can unlock it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName RequiredKey;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") bool bStartOpen = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot", meta = (Units = "deg")) float MaxAngle = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot", meta = (Units = "cm")) float LeafWidth = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName DoorId;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") EBSSurface Surface = EBSSurface::Wood;

	UPROPERTY(EditAnywhere, Category = "BlindSpot|Door", meta = (Units = "cm")) float LeafHeight = 205.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Door", meta = (Units = "cm")) float LeafThickness = 5.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Door", meta = (Units = "cm")) float HandleHeight = 100.f;
	/** Distance of the handle from the free edge. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Door", meta = (Units = "cm")) float HandleInset = 8.f;
	/** Degrees per second added for one unit of look input. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Door") float DragGain = 14.f;
	/** Loose objects heavier than this wedge the door; lighter ones are pushed away. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Door", meta = (Units = "kg")) float BlockMassKg = 35.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Door") bool bAllowKeyhole = true;
	/** Optional full screen keyhole mask (post process domain). */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Door") TSoftObjectPtr<UMaterialInterface> KeyholeMaterial;
	/** None picks Gate_Creak for leaves wider than 130 cm, else Door_Open. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Door") FName CreakCue;
	/** Sound that still passes when the door is shut, 0..1. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Door", meta = (ClampMin = "0", ClampMax = "1")) float ClosedTransmission = 0.2f;

	UPROPERTY(BlueprintAssignable, Category = "BlindSpot") FBSDoorStateChanged OnDoorStateChanged;

	/** No effect while locked. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void Open(bool bSlam = false);
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void Close(bool bSlam = false);
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void SetLocked(bool bNewLocked);
	UFUNCTION(BlueprintPure, Category = "BlindSpot") bool IsOpen() const;
	UFUNCTION(BlueprintPure, Category = "BlindSpot") bool IsLocked() const { return bLocked; }
	/** Degrees from closed, always positive. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot") float GetOpenAngle() const { return Model.GetTravel(); }
	/** Someone tries the handle from the other side. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void RattleHandle();
	/** True when the way is or will be clear, false when locked or wedged. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") bool AIRequestOpen();

	/** 1 = nothing in the way, ClosedTransmission = shut. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Sound") float GetSoundTransmission() const;
	/** Product over every doorway crossed by the segment; multiply into occlusion so an opening door lets sound through. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot|Sound", meta = (WorldContext = "WorldContext"))
	static float GetSoundTransmissionBetween(const UObject* WorldContext, FVector From, FVector To);

	bool IsPeeking() const { return bPeeking; }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit) override;
	virtual void DragInteract_Implementation(APawn* InstigatorPawn, FVector2D LookDelta, float DeltaTime) override;
	virtual void EndInteract_Implementation(APawn* InstigatorPawn) override;
	virtual EBSInteractionType GetInteractionType_Implementation() const override;
	virtual bool GetHandTarget_Implementation(FTransform& OutTransform) const override;
	virtual FName GetSaveId_Implementation() const override;
	virtual void CaptureState_Implementation(FBSActorState& OutState) const override;
	virtual void RestoreState_Implementation(const FBSActorState& State) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual FName ResolvePromptKey(const APawn* InstigatorPawn) const override;

private:
	float SwingSign() const { return MaxAngle < 0.f ? -1.f : 1.f; }
	void ConfigureModel();
	void Wake();
	void ApplyAngle();
	/** Local frame of the leaf at a given travel, in world space. */
	FTransform LeafTransformAt(float Travel) const;
	/** Pushes light props, returns false when something stops the leaf. */
	bool ClearPath(float DeltaSeconds);
	void HandleStep(const BSLogic::FDoorStep& Step);
	void HandleBlocked(float DeltaSeconds, float SpeedBefore);
	void UpdateCreak(float SpeedAbs);
	void StopCreak(float FadeSeconds);
	void AnimateHandle(float DeltaSeconds);
	void ReportOpenState();
	void TryUnlock(APawn* User);
	void UpdateNavigation();
	void RestoreLeafCollision();
	/** -1 or +1: side of the leaf the location is on. */
	float SideOf(const FVector& Location) const;
	bool CanPeek(const APawn* User) const;
	void StartPeek(APawn* User);
	void StopPeek();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> SceneRoot;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> FrameComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> LeafPivot;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> LeafComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> HandleComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UCameraComponent> KeyholeCamera;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UBoxComponent> NavBlocker;

	BSLogic::FDoorModel Model;
	TWeakObjectPtr<UAudioComponent> Creak;
	TWeakObjectPtr<APawn> LastUser;
	FTimerHandle LeafCollisionTimer;
	FRotator PeekBase = FRotator::ZeroRotator;
	FVector2D PeekLook = FVector2D::ZeroVector;
	float CreakBaseVolume = 1.f;
	float HandleAngle = 0.f;
	float RattleTime = 0.f;
	float BlockedTime = 0.f;
	float WedgeTime = 0.f;
	float DragAmount = 0.f;
	double DragStartTime = 0.0;
	double NextNoiseTime = 0.0;
	double NextCreakTime = 0.0;
	bool bDragging = false;
	bool bHandPushes = false;
	bool bPeeking = false;
	bool bReportedOpen = false;
	bool bAIDriven = false;
};

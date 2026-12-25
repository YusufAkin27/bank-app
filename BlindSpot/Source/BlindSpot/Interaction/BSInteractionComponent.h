#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/BSTypes.h"
#include "Engine/HitResult.h"
#include "BSInteractionComponent.generated.h"

class ABSPhysicsProp;
class APawn;
class UPhysicsHandleComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FBSFocusChanged, AActor*, FocusedActor);

/**
 * Finds what the player looks at and runs press, hold and drag interactions on it.
 *
 * The owning pawn forwards input: StartInteract / StopInteract for the use key and HandleLookInput for every look
 * delta; while HandleLookInput returns true the camera must not turn. Press calls BeginInteract at once, Hold calls
 * it when the hold completes, Drag calls it at once and then DragInteract every frame. EndInteract follows on release.
 * While a prop is carried the use key drops it when tapped and throws it when held.
 */
UCLASS(ClassGroup = (BlindSpot), meta = (BlueprintSpawnableComponent))
class BLINDSPOT_API UBSInteractionComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UBSInteractionComponent();

	UFUNCTION(BlueprintPure, Category = "Interaction")
	AActor* GetFocusedActor() const { return Focused.Get(); }

	UPROPERTY(BlueprintAssignable, Category = "Interaction")
	FBSFocusChanged OnFocusChanged;

	UFUNCTION(BlueprintCallable, Category = "Interaction")
	void StartInteract();

	UFUNCTION(BlueprintCallable, Category = "Interaction")
	void StopInteract();

	/** Returns true when an ongoing drag took the input. */
	bool HandleLookInput(FVector2D LookDelta);

	/** Ends any interaction and drops the carried prop: player hit, hidden, dead or travelling. */
	UFUNCTION(BlueprintCallable, Category = "Interaction")
	void CancelInteraction();

	UFUNCTION(BlueprintCallable, Category = "Interaction")
	void SetInteractionEnabled(bool bEnable);

	UFUNCTION(BlueprintPure, Category = "Interaction")
	bool IsDragging() const { return Active.IsValid() && ActiveType == EBSInteractionType::Drag; }

	UFUNCTION(BlueprintPure, Category = "Interaction")
	bool IsCarrying() const { return Carried.IsValid(); }

	/** Hand IK goal of the object in use, else of the focused one. */
	bool GetHandTarget(FTransform& OutTransform) const;

	void BeginCarry(ABSPhysicsProp* Prop);
	void DropCarried();
	/** 0 = lob, 1 = full strength. */
	void ThrowCarried(float Charge01);

	UPROPERTY(EditAnywhere, Category = "Interaction", meta = (Units = "cm")) float Reach = 230.f;
	UPROPERTY(EditAnywhere, Category = "Interaction", meta = (Units = "cm")) float AssistRadius = 14.f;
	/** Focus survives this long after the target slips out of view. */
	UPROPERTY(EditAnywhere, Category = "Interaction", meta = (Units = "s")) float FocusGrace = 0.12f;
	UPROPERTY(EditAnywhere, Category = "Interaction", meta = (Units = "cm")) float CarryDistance = 85.f;
	UPROPERTY(EditAnywhere, Category = "Interaction", meta = (Units = "s")) float ThrowHoldSeconds = 0.25f;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	APawn* GetPawn() const;
	bool GetView(FVector& OutLocation, FVector& OutForward) const;
	bool IsUsable(const AActor* Actor) const;
	AActor* FindTarget(FHitResult& OutHit, bool& bOutDirect) const;
	void UpdateFocus(float DeltaTime);
	void SetFocus(AActor* NewFocus, const FHitResult& Hit);
	void UpdatePrompt();
	void HidePrompt();
	void UpdateActive(float DeltaTime);
	void FinishActive();
	void UpdateCarry();
	void RefreshTickRate();

	UPROPERTY(Transient)
	TObjectPtr<UPhysicsHandleComponent> PhysicsHandle;

	TWeakObjectPtr<AActor> Focused;
	TWeakObjectPtr<AActor> Pending;
	TWeakObjectPtr<AActor> Active;
	TWeakObjectPtr<ABSPhysicsProp> Carried;
	FHitResult FocusHit;
	FHitResult ActiveHit;
	FRotator CarryRotationOffset = FRotator::ZeroRotator;
	FVector2D PendingLook = FVector2D::ZeroVector;
	EBSInteractionType ActiveType = EBSInteractionType::Press;
	FString ShownPrompt;
	float PendingTime = 0.f;
	float HoldTime = 0.f;
	double ThrowPressTime = 0.0;
	bool bHoldFired = false;
	bool bThrowArmed = false;
	bool bPromptVisible = false;
	bool bInteractionEnabled = true;
};

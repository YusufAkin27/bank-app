// Shared interfaces. Owned by the integrator: do not edit from a feature module.
#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "Core/BSTypes.h"
#include "BSInterfaces.generated.h"

UINTERFACE(BlueprintType)
class BLINDSPOT_API UInteractable : public UInterface
{
	GENERATED_BODY()
};

/** Anything the player can look at and use. Call through IInteractable::Execute_X. */
class BLINDSPOT_API IInteractable
{
	GENERATED_BODY()
public:
	UFUNCTION(BlueprintNativeEvent, Category = "Interaction") bool CanInteract(APawn* InstigatorPawn) const;
	UFUNCTION(BlueprintNativeEvent, Category = "Interaction") FText GetInteractionText(APawn* InstigatorPawn) const;
	UFUNCTION(BlueprintNativeEvent, Category = "Interaction") EBSInteractionType GetInteractionType() const;
	/** Seconds to hold for EBSInteractionType::Hold. */
	UFUNCTION(BlueprintNativeEvent, Category = "Interaction") float GetHoldDuration() const;
	UFUNCTION(BlueprintNativeEvent, Category = "Interaction") void BeginInteract(APawn* InstigatorPawn, const FHitResult& Hit);
	/** Drag only: raw look input while held; the camera is locked meanwhile. */
	UFUNCTION(BlueprintNativeEvent, Category = "Interaction") void DragInteract(APawn* InstigatorPawn, FVector2D LookDelta, float DeltaTime);
	UFUNCTION(BlueprintNativeEvent, Category = "Interaction") void EndInteract(APawn* InstigatorPawn);
	UFUNCTION(BlueprintNativeEvent, Category = "Interaction") void SetFocused(bool bFocused);
	/** World transform for hand IK; return false when there is none. */
	UFUNCTION(BlueprintNativeEvent, Category = "Interaction") bool GetHandTarget(FTransform& OutTransform) const;
};

UINTERFACE(BlueprintType)
class BLINDSPOT_API UBSSaveable : public UInterface
{
	GENERATED_BODY()
};

/** World actor persisted by UBSSaveSubsystem. */
class BLINDSPOT_API IBSSaveable
{
	GENERATED_BODY()
public:
	/** Stable, unique per map. None = not saved. */
	UFUNCTION(BlueprintNativeEvent, Category = "Save") FName GetSaveId() const;
	UFUNCTION(BlueprintNativeEvent, Category = "Save") void CaptureState(FBSActorState& OutState) const;
	UFUNCTION(BlueprintNativeEvent, Category = "Save") void RestoreState(const FBSActorState& State);
};

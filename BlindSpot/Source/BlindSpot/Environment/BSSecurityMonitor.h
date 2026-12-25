#pragma once

#include "CoreMinimal.h"
#include "Interaction/BSInteractableActor.h"
#include "BSSecurityMonitor.generated.h"

class ABSSecurityCamera;
class UAudioComponent;
class UBoxComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UPointLightComponent;
class UStaticMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FBSMonitorCameraChanged, FName, CameraId);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FBSMonitorReveal);

/**
 * CRT with a selector box: buttons KAMERA 1-4 and SIRALI (automatic cycling). The screen faces +Y.
 *
 * With bRevealMonitor the first camera (this very room) shows the Witness behind the player once every camera has been
 * watched. The figure exists only in the capture; it is gone when the player turns round.
 *
 * The screen material needs the texture parameter ScreenTexture; the scalars StaticAmount (0..1) and EmissiveStrength
 * are optional. Otherwise a slot named *Screen* gets the picture as its emission map E, and without that a plane with
 * ScreenMaterial is put in front of the mesh.
 */
UCLASS()
class BLINDSPOT_API ABSSecurityMonitor : public ABSInteractableActor
{
	GENERATED_BODY()

public:
	static constexpr int32 ButtonCount = 5;
	/** SIRALI. */
	static constexpr int32 SequenceButton = 4;

	ABSSecurityMonitor();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> Mesh;
	/** Order of the buttons; the first camera shows the monitor's own room. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TArray<FName> CameraIds;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") bool bRevealMonitor = false;

	/** Box with the buttons; stands beside the monitor. Without it the buttons are not usable, looking at the screen still is. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot|Selector") TSoftObjectPtr<UStaticMesh> SelectorMesh;
	/** One button, origin at its centre, front towards +Y. Its material's EmissiveStrength is the lit value. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot|Selector") TSoftObjectPtr<UStaticMesh> ButtonMesh;
	/** Different switch for SIRALI, optional. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Selector") TSoftObjectPtr<UStaticMesh> SequenceButtonMesh;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Selector") FVector SelectorOffset = FVector(52.0, 4.0, 0.0);
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Selector") FRotator SelectorRotation = FRotator(0.0, 8.0, 0.0);
	/** Button centres in the selector's frame; empty = spread over the front of the box. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Selector") TArray<FVector> ButtonOffsets;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Selector", meta = (Units = "s")) float SequenceSeconds = 4.f;

	UPROPERTY(EditAnywhere, Category = "BlindSpot|Screen") FName Circuit = TEXT("Security");
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Screen") TSoftObjectPtr<UMaterialInterface> ScreenMaterial;
	/** Fallback screen plane: centre and size. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Screen") FVector ScreenOffset = FVector(0.0, 21.0, 24.0);
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Screen") FVector2D ScreenSize = FVector2D(38.0, 29.0);
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Screen", meta = (Units = "cm")) float WatchDistance = 420.f;
	/** Longest time the figure stays; it leaves earlier when the player turns round. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Reveal", meta = (Units = "s")) float RevealSeconds = 14.f;
	/** Marker (actor tag) where the figure stands; without it the figure stands behind the player. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Reveal") FName RevealMarker = TEXT("Mark_BehindPlayer");

	UPROPERTY(BlueprintAssignable, Category = "BlindSpot") FBSMonitorCameraChanged OnCameraChanged;
	/** The figure is on the screen; story flag Demo.CameraReveal is set. */
	UPROPERTY(BlueprintAssignable, Category = "BlindSpot") FBSMonitorReveal OnReveal;
	UPROPERTY(BlueprintAssignable, Category = "BlindSpot") FBSMonitorReveal OnRevealFinished;

	/** Index into CameraIds. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void SelectCamera(int32 Index);
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void SetSequence(bool bOn);
	/** Shows the first camera with the figure at once; false when it cannot. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") bool TriggerReveal();
	UFUNCTION(BlueprintPure, Category = "BlindSpot") bool HasRevealed() const { return bRevealed; }
	UFUNCTION(BlueprintPure, Category = "BlindSpot") bool HasSeenAllCameras() const;
	UFUNCTION(BlueprintPure, Category = "BlindSpot") bool IsWatched() const { return bWatched; }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool CanInteract_Implementation(APawn* InstigatorPawn) const override;
	virtual FText GetInteractionText_Implementation(APawn* InstigatorPawn) const override;
	virtual void BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit) override;
	virtual bool GetHandTarget_Implementation(FTransform& OutTransform) const override;
	virtual void CaptureState_Implementation(FBSActorState& OutState) const override;
	virtual void RestoreState_Implementation(const FBSActorState& State) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UFUNCTION()
	void HandleCircuitChanged(FName ChangedCircuit, bool bNowPowered);
	/** Uses the mesh's own "Screen" slot when its material only has the general emission map E. */
	void UseEmissiveSlot();
	void UpdatePower();
	void Poll();
	void NextInSequence();
	void ShowCamera(int32 Index);
	void ReleaseCamera();
	void FinishReveal();
	void BurstStatic(float Amount);
	void ApplyScreen();
	void ApplyButtons();
	void PressButton(int32 Button);
	void ReleaseButton();
	/** Button under the crosshair or INDEX_NONE. */
	int32 AimedButton(const APawn* User) const;
	bool IsButtonUsable(int32 Button) const;
	FVector ButtonLocation(int32 Button) const;

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> MeshComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> ScreenPlane;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UPointLightComponent> ScreenGlow;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> SelectorComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TArray<TObjectPtr<UStaticMeshComponent>> Buttons;
	UPROPERTY(VisibleAnywhere, Category = "Components") TArray<TObjectPtr<UBoxComponent>> ButtonZones;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Screen;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> ButtonMaterials;
	UPROPERTY(Transient) TObjectPtr<ABSSecurityCamera> ActiveCamera;
	TArray<float> ButtonEmissive;
	TArray<int32> ButtonOfMaterial;
	TArray<float> SecondsSeen;
	TWeakObjectPtr<UAudioComponent> Hum;
	FTimerHandle PollTimer;
	FTimerHandle SequenceTimer;
	FTimerHandle PowerTimer;
	FTimerHandle ButtonTimer;
	FName ScreenTextureParameter;
	float ScreenEmissive = 1.f;
	float FailedReveal = 0.f;
	float StaticAmount = 0.f;
	float RevealTime = 0.f;
	int32 CameraIndex = 0;
	int32 PressedButton = INDEX_NONE;
	bool bPowered = true;
	bool bWatched = false;
	bool bSequence = false;
	bool bRevealed = false;
	bool bFigureShown = false;
};

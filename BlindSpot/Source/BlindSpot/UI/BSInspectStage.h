#pragma once

#include "Components/Widget.h"
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Styling/SlateBrush.h"
#include "BSInspectStage.generated.h"

class SBSTargetImage;
class USceneCaptureComponent2D;
class USpotLightComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UTextureRenderTarget2D;

/** A small dark set far below the map: one item, a warm key and a cold rim light, one capture camera. */
UCLASS(NotPlaceable, NotBlueprintable)
class ABSInspectStage : public AActor
{
	GENERATED_BODY()

public:
	ABSInspectStage();

	static ABSInspectStage* Spawn(UWorld* World, FIntPoint Resolution);

	void SetItem(const TSoftObjectPtr<UStaticMesh>& Mesh);
	/** Degrees around the vertical axis and the camera's right axis. */
	void Turn(float Yaw, float Pitch);
	/** Positive = closer. */
	void Zoom(float Steps);
	void Flip();
	bool IsShowingBack() const;
	/** Moves smoothly and renders one frame. Called by the page, so it also works while the game is paused. */
	void Advance(float DeltaTime);
	UTextureRenderTarget2D* GetTarget() const { return Target; }

private:
	UPROPERTY() TObjectPtr<USceneComponent> Pivot;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Item;
	UPROPERTY() TObjectPtr<USceneCaptureComponent2D> Camera;
	UPROPERTY() TObjectPtr<USpotLightComponent> Key;
	UPROPERTY() TObjectPtr<USpotLightComponent> Rim;
	UPROPERTY(Transient) TObjectPtr<UTextureRenderTarget2D> Target;

	FQuat Wanted = FQuat::Identity;
	/** Readable side in item space. */
	FVector FrontAxis = FVector::ForwardVector;
	float BaseDistance = 60.f;
	float ZoomFactor = 1.f;
	float WantedZoom = 1.f;
};

/** Draws the stage picture and ignores its alpha, which a scene capture leaves undefined. */
UCLASS()
class UBSTargetImage : public UWidget
{
	GENERATED_BODY()

public:
	void SetTarget(UTextureRenderTarget2D* InTarget);
	virtual void ReleaseSlateResources(bool bReleaseChildren) override;

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;

private:
	UPROPERTY(Transient) FSlateBrush Brush;
	TSharedPtr<SBSTargetImage> Image;
};

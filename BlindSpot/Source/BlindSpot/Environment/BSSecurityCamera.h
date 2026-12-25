#pragma once

#include "CoreMinimal.h"
#include "Interaction/BSSaveableActor.h"
#include "BSSecurityCamera.generated.h"

class USceneCaptureComponent2D;
class UStaticMeshComponent;
class UTextureRenderTarget2D;

/** Surveillance camera looking along +X. Renders a few frames per second and only while somebody watches the feed. */
UCLASS()
class BLINDSPOT_API ABSSecurityCamera : public ABSSaveableActor
{
	GENERATED_BODY()

public:
	ABSSecurityCamera();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName CameraId;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> Mesh;

	UPROPERTY(EditAnywhere, Category = "BlindSpot|Camera", meta = (ClampMin = "1", ClampMax = "30")) float FramesPerSecond = 8.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Camera") FIntPoint Resolution = FIntPoint(640, 480);
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Camera", meta = (Units = "deg")) float FieldOfView = 84.f;
	/** Lens in front of the mesh. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Camera") FVector LensOffset = FVector(18.0, 0.0, 0.0);
	/** Slow sweep to both sides; 0 = fixed. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Camera", meta = (Units = "deg")) float PanDegrees = 0.f;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Camera", meta = (Units = "s")) float PanSeconds = 14.f;
	/** Exposure gain in stops: the cameras see more in the dark than the eye. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Camera") float ExposureBias = 1.6f;

	void AddWatcher(const UObject* Watcher);
	void RemoveWatcher(const UObject* Watcher);
	/** Created on first use. */
	UTextureRenderTarget2D* GetFeed();

	static ABSSecurityCamera* Find(const UObject* Context, FName Id);

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual FName GetSaveId_Implementation() const override;

protected:
	virtual void BeginPlay() override;

private:
	void CaptureFrame();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> SceneRoot;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> Head;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> MeshComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneCaptureComponent2D> Capture;
	UPROPERTY(Transient) TObjectPtr<UTextureRenderTarget2D> Feed;
	TArray<TWeakObjectPtr<const UObject>> Watchers;
	FTimerHandle FrameTimer;
};

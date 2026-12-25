#pragma once

#include "CoreMinimal.h"
#include "Interaction/BSSaveableActor.h"
#include "BSMirrorActor.generated.h"

class UMaterialInstanceDynamic;
class UMaterialInterface;
class USceneCaptureComponent2D;
class UStaticMeshComponent;
class UTextureRenderTarget2D;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FBSMirrorFigure, bool, bVisible);

/**
 * Planar mirror facing +Y. The scene is rendered from the reflected eye through the mirror rectangle, so the picture
 * maps straight onto the surface and nothing behind the mirror is drawn. DelaySeconds shows older frames: the
 * reflection follows the player late. Renders only while the player can see it.
 *
 * MirrorMaterial: unlit, texture parameter ReflectionTexture on UV0, multiplied by EyeAdaptationInverse.
 */
UCLASS()
class BLINDSPOT_API ABSMirrorActor : public ABSSaveableActor
{
	GENERATED_BODY()

public:
	ABSMirrorActor();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<UStaticMesh> Mesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot", meta = (Units = "s", ClampMin = "0", ClampMax = "2")) float DelaySeconds = 0.f;

	UPROPERTY(EditAnywhere, Category = "BlindSpot|Mirror") TSoftObjectPtr<UMaterialInterface> MirrorMaterial;
	/** Width and height of the glass; zero = from the mesh. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Mirror") FVector2D GlassSize = FVector2D::ZeroVector;
	/** Centre of the glass; zero = from the mesh. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Mirror") FVector GlassCenter = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Mirror", meta = (ClampMin = "5", ClampMax = "60")) float FramesPerSecond = 30.f;
	/** Pixels along the longer side. */
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Mirror", meta = (ClampMin = "128", ClampMax = "1536")) int32 PixelCount = 768;
	UPROPERTY(EditAnywhere, Category = "BlindSpot|Mirror", meta = (Units = "cm")) float ActiveDistance = 650.f;

	/** The Witness stands behind the player, only in the glass, until Seconds pass or the player turns round. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") bool ShowFigureBehindPlayer(float Seconds, float Distance = 130.f);
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void HideFigure();
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void SetDelay(float NewDelaySeconds);
	UFUNCTION(BlueprintPure, Category = "BlindSpot") bool IsPlayerLookingIn() const { return bWatched; }

	UPROPERTY(BlueprintAssignable, Category = "BlindSpot") FBSMirrorFigure OnFigureChanged;

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void CaptureState_Implementation(FBSActorState& OutState) const override;
	virtual void RestoreState_Implementation(const FBSActorState& State) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	struct FReflectionFrame
	{
		double Time = -1.0;
	};

	void Poll();
	void AllocateFrames();
	void ResolveGlass(FVector& OutCenter, FVector2D& OutSize) const;
	/** False when the eye is not in front of the glass. */
	bool PlaceCapture(const FVector& Eye);
	void ShowDelayedFrame(double Now);

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> MeshComponent;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> Glass;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneCaptureComponent2D> Capture;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Surface;
	/** Ring buffer, one entry without delay. */
	UPROPERTY(Transient) TArray<TObjectPtr<UTextureRenderTarget2D>> Targets;
	TArray<FReflectionFrame> Frames;
	FTimerHandle PollTimer;
	FTimerHandle FigureTimer;
	int32 WriteIndex = 0;
	int32 ShownIndex = INDEX_NONE;
	bool bWatched = false;
	bool bFigure = false;
};

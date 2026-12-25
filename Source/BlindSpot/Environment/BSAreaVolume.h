#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "BSAreaVolume.generated.h"

class UBoxComponent;

/** Names a part of the map: ambience, horror events and the map screen ask for the player's area. Origin = centre. */
UCLASS()
class BLINDSPOT_API ABSAreaVolume : public AActor
{
	GENERATED_BODY()

public:
	ABSAreaVolume();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName AreaId;
	/** Half size. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FVector Extent = FVector(300.0, 300.0, 150.0);
	/** Small, Medium, Large or Outdoor; read by the audio module for reverb. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName RoomSize = TEXT("Medium");

	/** Cubic centimetres. */
	double GetSize() const;

	virtual void OnConstruction(const FTransform& Transform) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UFUNCTION()
	void HandleBegin(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);
	UFUNCTION()
	void HandleEnd(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex);
	void Notify(const AActor* Actor, const UPrimitiveComponent* Component, bool bEntered);

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UBoxComponent> Box;
};

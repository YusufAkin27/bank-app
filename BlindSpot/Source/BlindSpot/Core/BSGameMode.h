#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "BSGameMode.generated.h"

UCLASS()
class BLINDSPOT_API ABSGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	ABSGameMode();

	virtual void StartPlay() override;
	virtual UClass* GetDefaultPawnClassForController_Implementation(AController* InController) override;
	virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;

	UFUNCTION(BlueprintPure, Category = "BlindSpot") bool IsMenuMap() const;

private:
	UFUNCTION() void HandlePlayerDied();
	void ShowDeathScreen();

	FTimerHandle DeathTimer;
};

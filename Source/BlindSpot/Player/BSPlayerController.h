#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "BSPlayerController.generated.h"

class ABSPlayerCharacter;
class UBSInputConfig;
class UBSUISubsystem;

UCLASS()
class BLINDSPOT_API ABSPlayerController : public APlayerController
{
	GENERATED_BODY()
public:
	ABSPlayerController();

	virtual void PostInitializeComponents() override;
	virtual void BeginPlay() override;
	virtual void SetupInputComponent() override;

	UFUNCTION(BlueprintPure, Category = "Input") UBSInputConfig* GetInputConfig() const { return InputConfig; }

	/** Shows the cursor and stops gameplay input while a menu is open. Pausing is up to the caller. */
	UFUNCTION(BlueprintCallable, Category = "Input") void SetUIMode(bool bUI);
	UFUNCTION(BlueprintPure, Category = "Input") bool IsUIMode() const { return bUIMode; }

protected:
	virtual void OnPossess(APawn* InPawn) override;

private:
	void ApplyMappingContext();
	void HandleBindingsChanged();
	void HandlePause();
	void HandleInventory();
	void HandleJournal();
	void HandleMap();
	void OpenInventoryNow();
	/** False while a cinematic, death or travel owns the screen. */
	bool CanOpenScreens() const;
	UBSUISubsystem* GetUI() const;
	ABSPlayerCharacter* GetBSCharacter() const;

	UPROPERTY(Transient) TObjectPtr<UBSInputConfig> InputConfig;
	FTimerHandle BagTimer;
	bool bUIMode = false;
};

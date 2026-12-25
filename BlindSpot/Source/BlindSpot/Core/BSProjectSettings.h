#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "BSProjectSettings.generated.h"

class ACharacter;
class UAnimInstance;
class UDataTable;
class USkeletalMesh;
class UTextureLightProfile;

/** Project Settings > Game > BLIND SPOT. Values live in Config/DefaultGame.ini. */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "BLIND SPOT"))
class BLINDSPOT_API UBSProjectSettings : public UDeveloperSettings
{
	GENERATED_BODY()
public:
	UBSProjectSettings();

	static const UBSProjectSettings* Get();

	virtual FName GetCategoryName() const override;

	/** Long package path of a map id ("L_Forest"). Empty for an unknown id. */
	static FString GetMapPath(FName Map);

	UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category = "Data") TSoftObjectPtr<UDataTable> ItemTable;
	UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category = "Data") TSoftObjectPtr<UDataTable> DocumentTable;
	UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category = "Data") TSoftObjectPtr<UDataTable> AudioCueTable;
	UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category = "Data") TSoftObjectPtr<UDataTable> HorrorEventTable;
	UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category = "Data") TSoftObjectPtr<UDataTable> ObjectiveTable;
	UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category = "Data") TSoftObjectPtr<UDataTable> LightingStateTable;

	UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category = "AI") TSoftClassPtr<ACharacter> CreatureClass;

	/** Third-person body; the head is a separate mesh, or uses the slots MI_Ply_Head / MI_Ply_Hair. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category = "Player") TSoftObjectPtr<USkeletalMesh> PlayerBodyMesh;
	UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category = "Player") TSoftObjectPtr<USkeletalMesh> PlayerHeadMesh;
	UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category = "Player") TSoftObjectPtr<USkeletalMesh> PlayerArmsMesh;
	UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category = "Player") TSoftClassPtr<UAnimInstance> PlayerBodyAnimClass;
	UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category = "Player") TSoftClassPtr<UAnimInstance> PlayerArmsAnimClass;
	UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category = "Player") TSoftObjectPtr<UTextureLightProfile> FlashlightIES;

	UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category = "Player") TMap<FName, int32> StartingItems;
};

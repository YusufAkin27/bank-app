#include "Core/BSProjectSettings.h"

#include "Animation/AnimInstance.h"
#include "Engine/DataTable.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/TextureLightProfile.h"
#include "GameFramework/Character.h"

UBSProjectSettings::UBSProjectSettings()
{
	StartingItems = {
		{ TEXT("Battery"), 2 },
		{ TEXT("OldPhoto"), 1 },
		{ TEXT("HospitalKey"), 1 },
		{ TEXT("Journal"), 1 },
		{ TEXT("Recorder"), 1 }
	};
}

const UBSProjectSettings* UBSProjectSettings::Get()
{
	return GetDefault<UBSProjectSettings>();
}

FName UBSProjectSettings::GetCategoryName() const
{
	return TEXT("Game");
}

FString UBSProjectSettings::GetMapPath(FName Map)
{
	static const TMap<FName, FString> Folders = {
		{ TEXT("L_MainMenu"), TEXT("MainMenu") },
		{ TEXT("L_Forest"), TEXT("Forest") },
		{ TEXT("L_Hospital"), TEXT("Hospital") },
		{ TEXT("L_Test_Corridor"), TEXT("Test") }
	};
	const FString* Folder = Folders.Find(Map);
	return Folder ? FString::Printf(TEXT("/Game/BlindSpot/Maps/%s/%s"), **Folder, *Map.ToString()) : FString();
}

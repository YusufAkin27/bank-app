#include "Horror/BSApparition.h"

#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Misc/PackageName.h"

namespace BSApparitionAssets
{
	const TCHAR* const ElifMesh = TEXT("/Game/BlindSpot/Characters/Elif/SK_Elif");
	const TCHAR* const ElifStand = TEXT("/Game/BlindSpot/Characters/Elif/A_Elif_StandBack");

	template <typename TAsset>
	TAsset* Load(const TCHAR* Package)
	{
		return TSoftObjectPtr<TAsset>(FSoftObjectPath(FString::Printf(TEXT("%s.%s"), Package, *FPackageName::GetShortName(Package)))).LoadSynchronous();
	}
}

ABSApparition::ABSApparition()
{
	PrimaryActorTick.bCanEverTick = false;
	Body = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Body"));
	SetRootComponent(Body);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCanEverAffectNavigation(false);
}

bool ABSApparition::IsElifAvailable()
{
	static const bool bAvailable = FPackageName::DoesPackageExist(BSApparitionAssets::ElifMesh) && FPackageName::DoesPackageExist(BSApparitionAssets::ElifStand);
	return bAvailable;
}

ABSApparition* ABSApparition::SpawnElif(UWorld* World, const FTransform& Floor)
{
	if (!World || !IsElifAvailable())
	{
		return nullptr;
	}
	USkeletalMesh* Mesh = BSApparitionAssets::Load<USkeletalMesh>(BSApparitionAssets::ElifMesh);
	UAnimSequence* Clip = BSApparitionAssets::Load<UAnimSequence>(BSApparitionAssets::ElifStand);
	if (!Mesh || !Clip)
	{
		return nullptr;
	}
	// Imported characters face +Y.
	const FTransform Placed(FRotator(0.0, Floor.Rotator().Yaw - 90.0, 0.0), Floor.GetLocation());
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ABSApparition* Figure = World->SpawnActor<ABSApparition>(ABSApparition::StaticClass(), Placed, Params);
	if (Figure)
	{
		Figure->Body->SetSkeletalMeshAsset(Mesh);
		Figure->Body->PlayAnimation(Clip, true);
	}
	return Figure;
}

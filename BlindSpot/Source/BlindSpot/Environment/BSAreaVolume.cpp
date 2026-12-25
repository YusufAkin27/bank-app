#include "Environment/BSAreaVolume.h"

#include "Components/BoxComponent.h"
#include "Environment/BSVariantSubsystem.h"
#include "Interaction/BSWorldHelpers.h"
#include "Player/BSPlayerCharacter.h"

ABSAreaVolume::ABSAreaVolume()
{
	PrimaryActorTick.bCanEverTick = false;
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Box->SetCollisionObjectType(ECC_WorldStatic);
	Box->SetCollisionResponseToAllChannels(ECR_Ignore);
	Box->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Box->SetGenerateOverlapEvents(true);
	Box->SetCanEverAffectNavigation(false);
	SetRootComponent(Box);
}

void ABSAreaVolume::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Box->SetBoxExtent(Extent);
}

double ABSAreaVolume::GetSize() const
{
	const FVector Scaled = Box->GetScaledBoxExtent();
	return Scaled.X * Scaled.Y * Scaled.Z * 8.0;
}

void ABSAreaVolume::BeginPlay()
{
	Super::BeginPlay();
	Box->OnComponentBeginOverlap.AddDynamic(this, &ABSAreaVolume::HandleBegin);
	Box->OnComponentEndOverlap.AddDynamic(this, &ABSAreaVolume::HandleEnd);
	if (const ABSPlayerCharacter* Player = BSWorld::GetPlayer(this))
	{
		if (Box->IsOverlappingActor(Player)) { Notify(Player, Cast<UPrimitiveComponent>(Player->GetRootComponent()), true); }
	}
}

void ABSAreaVolume::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UBSVariantSubsystem* Areas = BSWorld::WorldSubsystem<UBSVariantSubsystem>(this)) { Areas->NotifyArea(this, false); }
	Super::EndPlay(EndPlayReason);
}

void ABSAreaVolume::HandleBegin(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult)
{
	Notify(OtherActor, OtherComp, true);
}

void ABSAreaVolume::HandleEnd(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex)
{
	Notify(OtherActor, OtherComp, false);
}

void ABSAreaVolume::Notify(const AActor* Actor, const UPrimitiveComponent* Component, bool bEntered)
{
	// Only the capsule counts, not the camera or body meshes.
	if (AreaId.IsNone() || !Actor || !Actor->IsA<ABSPlayerCharacter>() || Component != Actor->GetRootComponent()) { return; }
	if (UBSVariantSubsystem* Areas = BSWorld::WorldSubsystem<UBSVariantSubsystem>(this)) { Areas->NotifyArea(this, bEntered); }
}

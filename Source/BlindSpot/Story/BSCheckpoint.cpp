#include "Story/BSCheckpoint.h"

#include "Components/BoxComponent.h"
#include "Horror/BSHorrorDirector.h"
#include "Interaction/BSWorldHelpers.h"
#include "Player/BSPlayerCharacter.h"
#include "Save/BSSaveSubsystem.h"
#include "TimerManager.h"

ABSCheckpoint::ABSCheckpoint()
{
	PrimaryActorTick.bCanEverTick = false;
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	SetRootComponent(Box);
	Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Box->SetCollisionResponseToAllChannels(ECR_Ignore);
	Box->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Box->SetGenerateOverlapEvents(true);
	Box->SetCanEverAffectNavigation(false);
	Box->SetBoxExtent(Extent);
}

void ABSCheckpoint::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Box->SetBoxExtent(Extent);
}

void ABSCheckpoint::BeginPlay()
{
	Super::BeginPlay();
	Box->SetBoxExtent(Extent);
	Box->OnComponentBeginOverlap.AddDynamic(this, &ABSCheckpoint::HandleBegin);
	Box->OnComponentEndOverlap.AddDynamic(this, &ABSCheckpoint::HandleEnd);
	GetWorldTimerManager().SetTimer(Timer, this, &ABSCheckpoint::Update, 0.5f, true, 1.f);
}

void ABSCheckpoint::HandleBegin(UPrimitiveComponent*, AActor* Other, UPrimitiveComponent*, int32, bool, const FHitResult&)
{
	if (Cast<ABSPlayerCharacter>(Other))
	{
		GetWorldTimerManager().SetTimer(Timer, this, &ABSCheckpoint::Update, 0.5f, true, 0.1f);
	}
}

void ABSCheckpoint::HandleEnd(UPrimitiveComponent*, AActor* Other, UPrimitiveComponent*, int32)
{
	if (Cast<ABSPlayerCharacter>(Other))
	{
		Update();
	}
}

void ABSCheckpoint::Update()
{
	const ABSPlayerCharacter* Player = BSWorld::GetPlayer(this);
	if (!Player)
	{
		return;
	}
	UBSHorrorDirector* Director = BSWorld::WorldSubsystem<UBSHorrorDirector>(this);
	const bool bNow = Box->IsOverlappingActor(Player);
	if (bNow != bInside)
	{
		bInside = bNow;
		if (bSafeZone && Director)
		{
			Director->SetSafeZone(bInside);
		}
	}
	if (!bInside)
	{
		GetWorldTimerManager().ClearTimer(Timer);
		return;
	}
	const FName Flag(*(TEXT("Checkpoint.") + CheckpointId.ToString()));
	if (CheckpointId.IsNone() || BSWorld::HasStoryFlag(this, Flag))
	{
		GetWorldTimerManager().ClearTimer(Timer);
		return;
	}
	// Never freeze a hopeless moment into the save.
	if (Player->GetHealth() <= 0.f || Player->IsSeated() || (Director && Director->IsBeingChased()))
	{
		return;
	}
	if (UBSSaveSubsystem* Saves = BSWorld::GameSubsystem<UBSSaveSubsystem>(this))
	{
		BSWorld::SetStoryFlag(this, Flag);
		Saves->AutoSave(CheckpointId);
	}
	GetWorldTimerManager().ClearTimer(Timer);
}

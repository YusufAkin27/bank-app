#include "Story/BSStoryTrigger.h"

#include "Components/BoxComponent.h"
#include "Interaction/BSWorldHelpers.h"
#include "Player/BSPlayerCharacter.h"
#include "TimerManager.h"

ABSStoryTrigger::ABSStoryTrigger()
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

void ABSStoryTrigger::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Box->SetBoxExtent(Extent);
}

void ABSStoryTrigger::BeginPlay()
{
	Super::BeginPlay();
	Box->SetBoxExtent(Extent);
	Box->OnComponentBeginOverlap.AddDynamic(this, &ABSStoryTrigger::HandleBegin);
	Box->OnComponentEndOverlap.AddDynamic(this, &ABSStoryTrigger::HandleEnd);
	// Whoever starts inside gets no begin event.
	GetWorldTimerManager().SetTimer(Waiting, this, &ABSStoryTrigger::Try, 0.3f, true);
}

void ABSStoryTrigger::HandleBegin(UPrimitiveComponent*, AActor* Other, UPrimitiveComponent*, int32, bool, const FHitResult&)
{
	if (Cast<ABSPlayerCharacter>(Other) && !(bFired && bOnce))
	{
		GetWorldTimerManager().SetTimer(Waiting, this, &ABSStoryTrigger::Try, 0.3f, true, 0.f);
	}
}

void ABSStoryTrigger::HandleEnd(UPrimitiveComponent*, AActor* Other, UPrimitiveComponent*, int32)
{
	if (Cast<ABSPlayerCharacter>(Other))
	{
		GetWorldTimerManager().ClearTimer(Waiting);
	}
}

void ABSStoryTrigger::Try()
{
	const ABSPlayerCharacter* Player = BSWorld::GetPlayer(this);
	if (!Player)
	{
		return;
	}
	if ((bFired && bOnce) || !Box->IsOverlappingActor(Player))
	{
		GetWorldTimerManager().ClearTimer(Waiting);
		return;
	}
	// A player sitting in the arriving car passes through without meaning it.
	if (Player->IsSeated() || (!RequiredFlag.IsNone() && !BSWorld::HasStoryFlag(this, RequiredFlag)))
	{
		return;
	}
	bFired = true;
	GetWorldTimerManager().ClearTimer(Waiting);
	BSWorld::SetStoryFlag(this, SetFlag);
}

void ABSStoryTrigger::CaptureState_Implementation(FBSActorState& OutState) const
{
	BSState::SetBool(OutState, TEXT("Fired"), bFired);
}

void ABSStoryTrigger::RestoreState_Implementation(const FBSActorState& State)
{
	bFired = BSState::GetBool(State, TEXT("Fired"), false);
}

#include "Interaction/BSSaveableActor.h"

ABSSaveableActor::ABSSaveableActor()
{
	PrimaryActorTick.bCanEverTick = false;
}

FName ABSSaveableActor::GetSaveId_Implementation() const
{
	return PersistentId;
}

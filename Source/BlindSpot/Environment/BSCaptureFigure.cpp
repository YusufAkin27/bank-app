#include "Environment/BSCaptureFigure.h"

#include "AI/BSCreatureCharacter.h"
#include "CollisionQueryParams.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Horror/BSSceneIndex.h"

bool BSCaptureFigure::Show(const UObject* Context, const FTransform& Floor)
{
	UBSSceneIndex* Index = UBSSceneIndex::Get(Context);
	ABSCreatureCharacter* Creature = Index ? Index->GetCreature(true) : nullptr;
	if (!Creature || Creature->IsPresent()) { return false; }
	Creature->SetPosed(Floor, EBSCreatureAnim::Observe, EBSCreaturePresence::CaptureOnly);
	return true;
}

void BSCaptureFigure::Move(const UObject* Context, const FTransform& Floor)
{
	UBSSceneIndex* Index = UBSSceneIndex::Get(Context);
	ABSCreatureCharacter* Creature = Index ? Index->GetCreature(false) : nullptr;
	if (Creature && Creature->IsPosed() && Creature->GetPresenceMode() == EBSCreaturePresence::CaptureOnly) { Creature->MovePosed(Floor); }
}

void BSCaptureFigure::Hide(const UObject* Context)
{
	UBSSceneIndex* Index = UBSSceneIndex::Get(Context);
	ABSCreatureCharacter* Creature = Index ? Index->GetCreature(false) : nullptr;
	if (Creature && Creature->IsPosed() && Creature->GetPresenceMode() == EBSCreaturePresence::CaptureOnly) { Creature->ClearPose(); }
}

FTransform BSCaptureFigure::BehindPawn(const APawn& Pawn, float Distance)
{
	const FVector Forward = FRotator(0.0, Pawn.GetViewRotation().Yaw, 0.0).Vector();
	const FVector Center = Pawn.GetActorLocation();
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(BSFigure), false, &Pawn);
	FVector Place = Center - Forward * Distance;
	FHitResult Hit;
	if (Pawn.GetWorld()->SweepSingleByChannel(Hit, Center, Place, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeSphere(28.f), Params))
	{
		Place = Hit.Location;
	}
	if (Pawn.GetWorld()->LineTraceSingleByChannel(Hit, Place, Place - FVector(0.0, 0.0, 300.0), ECC_WorldStatic, Params)) { Place = Hit.ImpactPoint; }
	else { Place.Z = Center.Z - Pawn.GetSimpleCollisionHalfHeight(); }
	return FTransform(Forward.Rotation(), Place);
}

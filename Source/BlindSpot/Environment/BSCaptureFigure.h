// The Witness as seen only by scene captures (security camera, mirror): the room itself stays empty.
#pragma once

#include "CoreMinimal.h"

class APawn;

namespace BSCaptureFigure
{
	/** False when the creature is busy elsewhere or missing. Floor = feet, facing +X. */
	bool Show(const UObject* Context, const FTransform& Floor);
	void Move(const UObject* Context, const FTransform& Floor);
	/** Ends a pose started with Show; leaves a creature that is really present alone. */
	void Hide(const UObject* Context);
	/** Free floor place right behind the pawn, facing it. */
	FTransform BehindPawn(const APawn& Pawn, float Distance);
}

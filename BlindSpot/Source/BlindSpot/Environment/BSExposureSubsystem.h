#pragma once

#include "CoreMinimal.h"
#include "Core/Logic/ExposureModel.h"
#include "Subsystems/WorldSubsystem.h"
#include "BSExposureSubsystem.generated.h"

/**
 * Matches lights whose strength is written in C++ to the exposure of the map: factor on the value tuned for EV100 -1..2.
 * Reads the highest-priority unbound post process volume that sets an exposure range; 1 without one.
 * Values that a layout sets are already right for their map and must not be scaled.
 */
UCLASS()
class BLINDSPOT_API UBSExposureSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	/** Lights that shine in the dark. */
	static float DarkScale(const UObject* Context);
	/** Lamps and screens that light the room they are seen in. */
	static float LitScale(const UObject* Context);
	/** Scales only a property still at its class default; any other value was chosen for the map. */
	static float IfDefault(float Value, float ClassDefault, float Scale) { return Value == ClassDefault ? Value * Scale : Value; }

private:
	static BSLogic::ExposureRange Find(const UObject* Context);
	static BSLogic::ExposureRange Read(UWorld& World);

	BSLogic::ExposureRange Range;
	bool bRead = false;
};

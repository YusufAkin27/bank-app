// Clips that are played by native anim instances, without AnimBlueprint assets.
#pragma once

#include "CoreMinimal.h"

class UAnimSequence;
class USkeleton;
struct FPoseContext;

namespace BSAnimClips
{
	/** Null without a warning when the file does not exist (yet); with one when it belongs to another skeleton. */
	UAnimSequence* Load(const TCHAR* Folder, const FString& Asset, const USkeleton* Skeleton);

	/** The whole pose at a time in seconds. Any thread, inside FAnimInstanceProxy::Evaluate. */
	void Sample(const UAnimSequence& Clip, double Time, bool bLoop, FPoseContext& Output);
}

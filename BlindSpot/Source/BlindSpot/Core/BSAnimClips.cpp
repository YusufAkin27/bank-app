#include "Core/BSAnimClips.h"

#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/Skeleton.h"
#include "BlindSpot.h"
#include "Misc/PackageName.h"
#include "UObject/SoftObjectPtr.h"

UAnimSequence* BSAnimClips::Load(const TCHAR* Folder, const FString& Asset, const USkeleton* Skeleton)
{
	// Asked first: loading a missing asset would fill the log, and until all clips are made some are missing.
	const FString Package = FString(Folder) / Asset;
	if (!FPackageName::DoesPackageExist(Package))
	{
		return nullptr;
	}
	UAnimSequence* Clip = TSoftObjectPtr<UAnimSequence>(FSoftObjectPath(FString::Printf(TEXT("%s.%s"), *Package, *Asset))).LoadSynchronous();
	if (Clip && Skeleton && Clip->GetSkeleton() != Skeleton)
	{
		UE_LOG(LogBlindSpot, Warning, TEXT("Animation %s uses another skeleton and is ignored."), *Asset);
		return nullptr;
	}
	return Clip;
}

void BSAnimClips::Sample(const UAnimSequence& Clip, double Time, bool bLoop, FPoseContext& Output)
{
	FAnimationPoseData PoseData(Output);
	// VERIFY-UE58: FAnimExtractContext(double, bool, FDeltaTimeRecord, bool) argument list.
	const FAnimExtractContext Extraction(Time, false, FDeltaTimeRecord(), bLoop);
	Clip.GetAnimationPose(PoseData, Extraction);
}

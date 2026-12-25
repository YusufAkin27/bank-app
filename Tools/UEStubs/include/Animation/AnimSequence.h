// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Animation/AnimSequenceBase.h"
class UAnimSequence : public UAnimSequenceBase { UE_STUB_CLASS(UAnimSequence, UAnimSequenceBase) bool bEnableRootMotion; bool bForceRootLock; int32 GetNumberOfSampledKeys() const; };

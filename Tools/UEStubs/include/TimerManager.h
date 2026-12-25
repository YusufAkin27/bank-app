// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Engine/EngineTypes.h"
DECLARE_DELEGATE(FTimerDelegate)
class FTimerManager
{
public:
	template<class U> void SetTimer(FTimerHandle& H, U* O, typename FTimerDelegate::template TMethodPtr<U> F, float Rate, bool bLoop = false, float FirstDelay = -1.f) { static_assert(UEStub::CUObject<U>); }
	template<class U> void SetTimer(FTimerHandle& H, U* O, typename FTimerDelegate::template TConstMethodPtr<U> F, float Rate, bool bLoop = false, float FirstDelay = -1.f) {}
	void SetTimer(FTimerHandle&, const FTimerDelegate&, float Rate, bool bLoop, float FirstDelay = -1.f); void SetTimer(FTimerHandle&, float Rate, bool bLoop, float FirstDelay = -1.f); void SetTimer(FTimerHandle&, TFunction<void(void)>&&, float Rate, bool bLoop = false, float FirstDelay = -1.f);
	template<class U> FTimerHandle SetTimerForNextTick(U* O, typename FTimerDelegate::template TMethodPtr<U> F) { static_assert(UEStub::CUObject<U>); return {}; } template<class U> FTimerHandle SetTimerForNextTick(U* O, typename FTimerDelegate::template TConstMethodPtr<U> F) { return {}; } FTimerHandle SetTimerForNextTick(const FTimerDelegate&); FTimerHandle SetTimerForNextTick(TFunction<void(void)>&&);
	void ClearTimer(FTimerHandle&); void ClearAllTimersForObject(const void*); void PauseTimer(FTimerHandle); void UnPauseTimer(FTimerHandle); bool IsTimerActive(FTimerHandle) const; bool IsTimerPaused(FTimerHandle) const; bool IsTimerPending(FTimerHandle) const; bool TimerExists(FTimerHandle) const; float GetTimerElapsed(FTimerHandle) const; float GetTimerRemaining(FTimerHandle) const; float GetTimerRate(FTimerHandle) const;
};

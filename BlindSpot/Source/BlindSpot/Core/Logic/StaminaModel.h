// Engine-independent stamina and breathing model. Unit-tested in Tools/Tests/test_player_logic.cpp.
#pragma once

#include <algorithm>
#include <cmath>

namespace BSLogic
{
struct StaminaParams
{
	float RunSeconds = 9.f;            // full bar to empty while running
	float RegenSeconds = 13.f;         // empty to full while standing
	float RegenDelay = 1.1f;
	float WalkRegenScale = 0.6f;
	float CrouchRegenScale = 1.15f;
	float ExhaustedRegenScale = 0.8f;
	float RecoverThreshold = 0.35f;    // stamina needed before running is possible again
	float BreathRise = 0.45f;          // 1/s
	float BreathFall = 0.16f;          // 1/s
};

class StaminaModel
{
public:
	StaminaModel() = default;
	explicit StaminaModel(const StaminaParams& InParams) : P(InParams) {}

	void Tick(float Dt, bool bRunning, bool bMoving, bool bCrouched)
	{
		if (!(Dt > 0.f)) { return; }

		if (bRunning && !bExhausted)
		{
			SinceRun = 0.f;
			Value -= Dt / P.RunSeconds;
			if (Value <= 0.f)
			{
				Value = 0.f;
				bExhausted = true;
			}
		}
		else
		{
			const float Before = SinceRun;
			SinceRun += Dt;
			// Only the part of the step after the delay regenerates, so results do not depend on frame rate.
			const float Active = SinceRun - std::max(Before, P.RegenDelay);
			if (Active > 0.f)
			{
				float Scale = bMoving ? P.WalkRegenScale : 1.f;
				if (bCrouched) { Scale *= P.CrouchRegenScale; }
				if (bExhausted) { Scale *= P.ExhaustedRegenScale; }
				Value = std::min(1.f, Value + Active * Scale / P.RegenSeconds);
			}
			if (bExhausted && Value >= P.RecoverThreshold) { bExhausted = false; }
		}

		const float Target = bExhausted ? 1.f : std::pow(1.f - Value, 0.8f);
		const float Step = (Target > Breath ? P.BreathRise : P.BreathFall) * Dt;
		Breath = std::clamp(Breath + std::clamp(Target - Breath, -Step, Step), 0.f, 1.f);
	}

	/** Sudden loss (a hit, a scare). */
	void Drain(float Amount)
	{
		Value = std::clamp(Value - std::max(0.f, Amount), 0.f, 1.f);
		SinceRun = 0.f;
		if (Value <= 0.f) { bExhausted = true; }
	}

	void Reset(float NewValue = 1.f)
	{
		Value = std::clamp(NewValue, 0.f, 1.f);
		bExhausted = Value <= 0.f;
		Breath = 0.f;
		SinceRun = P.RegenDelay;
	}

	bool CanRun() const { return !bExhausted; }
	bool IsExhausted() const { return bExhausted; }
	float GetStamina01() const { return Value; }
	float GetBreathIntensity() const { return Breath; }
	/** Run speed multiplier: legs get heavy over the last quarter. */
	float GetRunSpeedScale() const { return 0.82f + 0.18f * std::clamp(Value / 0.25f, 0.f, 1.f); }

private:
	StaminaParams P;
	float Value = 1.f;
	float Breath = 0.f;
	float SinceRun = 1000.f;
	bool bExhausted = false;
};
}

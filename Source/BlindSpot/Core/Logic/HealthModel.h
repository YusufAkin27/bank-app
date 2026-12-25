// Engine-independent player health: damage, short invulnerability, slow regeneration.
#pragma once

#include <algorithm>

namespace BSLogic
{
struct HealthParams
{
	float Max = 100.f;
	float RegenDelay = 9.f;
	float RegenPerSecond = 2.2f;
	float InvulnerableSeconds = 0.9f;   // one swing must not register twice
};

class HealthModel
{
public:
	explicit HealthModel(const HealthParams& InParams = HealthParams()) : P(InParams), Value(InParams.Max) {}

	/** Returns the damage actually taken. */
	float ApplyDamage(float Damage)
	{
		if (IsDead() || !(Damage > 0.f) || SinceHit < P.InvulnerableSeconds) { return 0.f; }
		const float Taken = std::min(Value, Damage);
		Value -= Taken;
		SinceHit = 0.f;
		Pulse = 1.f;
		return Taken;
	}

	void Tick(float Dt)
	{
		if (!(Dt > 0.f)) { return; }
		const float Before = SinceHit;
		SinceHit += Dt;
		Pulse = std::max(0.f, Pulse - Dt * 1.4f);
		if (IsDead()) { return; }
		const float Active = SinceHit - std::max(Before, P.RegenDelay);
		if (Active > 0.f) { Value = std::min(P.Max, Value + Active * P.RegenPerSecond); }
	}

	void SetValue(float NewValue) { Value = std::clamp(NewValue, 0.f, P.Max); SinceHit = 1000.f; Pulse = 0.f; }
	void Heal(float Amount) { if (!IsDead()) { Value = std::min(P.Max, Value + std::max(0.f, Amount)); } }

	bool IsDead() const { return Value <= 0.f; }
	float GetValue() const { return Value; }
	/** 0 healthy .. 1 critical; stays 0 until a third of the health is gone. */
	float GetInjury01() const { return std::clamp((P.Max * 0.67f - Value) / (P.Max * 0.57f), 0.f, 1.f); }
	/** 1 right after a hit, fades within a second. */
	float GetHitPulse() const { return Pulse; }

private:
	HealthParams P;
	float Value;
	float SinceHit = 1000.f;
	float Pulse = 0.f;
};
}

// Engine-independent flashlight battery, dimming and flicker model.
#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

namespace BSLogic
{
struct BatteryParams
{
	float LifeSeconds = 540.f;
	float DimThreshold = 0.30f;     // charge below which the beam dims
	float FlickerThreshold = 0.15f;
	float MinBrightness = 0.22f;    // brightness just before the battery dies
};

class BatteryModel
{
public:
	explicit BatteryModel(const BatteryParams& InParams = BatteryParams(), uint32_t Seed = 0x9E3779B9u)
		: P(InParams), Rng(Seed ? Seed : 1u) {}

	void Tick(float Dt, bool bOn)
	{
		if (!(Dt > 0.f)) { return; }
		if (bOn && Charge > 0.f) { Charge = std::max(0.f, Charge - Dt / P.LifeSeconds); }
		MalfunctionLeft = std::max(0.f, MalfunctionLeft - Dt);

		const float Severity = GetFlickerSeverity();
		if (Severity <= 0.f || !bOn)
		{
			FlickerTarget = 1.f;
			SegmentLeft = 0.f;
			bInBurst = false;
		}
		else
		{
			// Quiet spells separated by short bursts of uneven dips; a sine or constant-rate blink reads as fake.
			SegmentLeft -= Dt;
			for (int Guard = 0; SegmentLeft <= 0.f && Guard < 8; ++Guard) { SegmentLeft += NextSegment(Severity); }
			SegmentLeft = std::max(SegmentLeft, 0.f);
		}

		const float Rate = FlickerTarget < Flicker ? 55.f : 26.f;   // the lamp dies faster than it recovers
		Flicker += (FlickerTarget - Flicker) * (1.f - std::exp(-Rate * Dt));
	}

	void Reload() { Charge = 1.f; }
	void SetCharge(float NewCharge) { Charge = std::clamp(NewCharge, 0.f, 1.f); }
	void TriggerMalfunction(float Seconds)
	{
		if (MalfunctionLeft <= 0.f) { SegmentLeft = 0.f; }   // start at once, not after the current quiet spell
		MalfunctionLeft = std::max(MalfunctionLeft, Seconds);
	}

	float GetCharge01() const { return Charge; }
	bool IsEmpty() const { return Charge <= 0.f; }
	bool IsMalfunctioning() const { return MalfunctionLeft > 0.f; }

	/** Steady brightness for the charge level: flat, then an accelerating drop, 0 when empty. */
	float GetSteadyBrightness() const
	{
		if (Charge <= 0.f) { return 0.f; }
		if (Charge >= P.DimThreshold) { return 1.f; }
		return P.MinBrightness + (1.f - P.MinBrightness) * std::pow(Charge / P.DimThreshold, 0.65f);
	}

	/** 0 = none, 1 = barely working. */
	float GetFlickerSeverity() const
	{
		if (MalfunctionLeft > 0.f) { return 1.f; }
		return Charge < P.FlickerThreshold ? 0.2f + 0.8f * (1.f - Charge / P.FlickerThreshold) : 0.f;
	}

	float GetFlicker() const { return Flicker; }
	float GetOutput() const { return GetSteadyBrightness() * Flicker; }

	/** The beam turns warmer as voltage sags. */
	float GetTemperature(float FullKelvin, float DyingKelvin) const
	{
		return DyingKelvin + (FullKelvin - DyingKelvin) * GetSteadyBrightness();
	}

private:
	float Random01()
	{
		Rng ^= Rng << 13; Rng ^= Rng >> 17; Rng ^= Rng << 5;
		return static_cast<float>(Rng & 0xFFFFFFu) / 16777216.f;
	}

	/** Chooses the next target level and returns how long it lasts. */
	float NextSegment(float Severity)
	{
		if (bInBurst && BurstLeft > 0)
		{
			--BurstLeft;
			bDark = !bDark;
			const float Depth = 0.35f + 0.65f * Severity * Random01();
			FlickerTarget = bDark ? std::max(0.f, 1.f - Depth) : 0.75f + 0.25f * Random01();
			return bDark ? 0.02f + 0.09f * Random01() * (1.f + Severity) : 0.02f + 0.11f * Random01();
		}
		if (bInBurst)
		{
			bInBurst = false;
			FlickerTarget = 1.f;
			const float R = Random01();
			return (0.25f + 6.5f * R * R) * (1.15f - Severity);
		}
		bInBurst = true;
		bDark = false;
		BurstLeft = 2 + static_cast<int>(Random01() * (3.f + 6.f * Severity));
		return 0.f;
	}

	BatteryParams P;
	uint32_t Rng;
	float Charge = 1.f;
	float MalfunctionLeft = 0.f;
	float Flicker = 1.f;
	float FlickerTarget = 1.f;
	float SegmentLeft = 0.f;
	int BurstLeft = 0;
	bool bInBurst = false;
	bool bDark = false;
};
}

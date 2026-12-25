// Reality Stability 0..100 and the effects it allows. Pure C++.
#pragma once

#include <algorithm>

namespace BSLogic
{
	enum class ERealityTier : int { Stable, Shifting, Unreliable, Broken };

	struct RealityInputs
	{
		bool bInDarkness = false;
		bool bCreatureVisible = false;
		bool bSafeZone = false;
		bool bBeingChased = false;
		float Tension = 0.f;
	};

	class RealityModel
	{
	public:
		float Get() const { return Stability; }
		void Set(float V) { Stability = std::clamp(V, 0.f, 100.f); }
		void Loss(float V) { Set(Stability - std::max(0.f, V)); }
		void Recover(float V) { Set(Stability + std::max(0.f, V)); }

		static ERealityTier TierOf(float V)
		{
			if (V >= 75.f) return ERealityTier::Stable;
			if (V >= 50.f) return ERealityTier::Shifting;
			if (V >= 25.f) return ERealityTier::Unreliable;
			return ERealityTier::Broken;
		}
		ERealityTier Tier() const { return TierOf(Stability); }

		/** Passive change. Darkness alone cannot push below 30: the player is never drained while solving a puzzle. */
		void Update(float Dt, const RealityInputs& In)
		{
			if (In.bSafeZone && !In.bBeingChased)
			{
				Recover(1.2f * Dt);
				return;
			}
			if (In.bCreatureVisible) Loss(0.9f * Dt);
			else if (In.bInDarkness && Stability > 30.f) Loss(0.10f * Dt);
			else if (!In.bInDarkness && In.Tension < 40.f && Stability < 70.f) Recover(0.08f * Dt);
		}

		/** 0..1 strength of continuous effects (ambience shift, colour drift). */
		float Distortion() const { return std::clamp((75.f - Stability) / 75.f, 0.f, 1.f); }
		/** Mean seconds between false sounds; 0 = none. */
		float FalseSoundInterval() const
		{
			switch (Tier())
			{
			case ERealityTier::Stable:     return 0.f;
			case ERealityTier::Shifting:   return 150.f;
			case ERealityTier::Unreliable: return 80.f;
			case ERealityTier::Broken:     return 50.f;
			}
			return 0.f;
		}
		bool AllowsVariantSwap() const { return Stability < 50.f; }

	private:
		float Stability = 100.f;
	};
}

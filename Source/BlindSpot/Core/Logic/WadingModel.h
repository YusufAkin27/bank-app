// Engine-independent wading model: water depth to speed and step noise.
#pragma once

#include <algorithm>

namespace BSLogic
{
struct WadingModel
{
	static constexpr float MaxDepthCm = 60.f;
	/** Below this it is only a wet floor: water footsteps, no resistance. */
	static constexpr float FilmDepthCm = 4.f;

	static float Depth01(float DepthCm)
	{
		return std::clamp((DepthCm - FilmDepthCm) / (MaxDepthCm - FilmDepthCm), 0.f, 1.f);
	}

	/** Resistance grows quickly at the shin and flattens at the thigh. */
	static float SpeedScale(float DepthCm)
	{
		const float D = Depth01(DepthCm);
		return 1.f - 0.55f * D * (1.6f - 0.6f * D);
	}

	static float NoiseScale(float DepthCm) { return DepthCm <= 0.f ? 1.f : 1.15f + 0.85f * Depth01(DepthCm); }

	static bool CanRun(float DepthCm) { return DepthCm < 35.f; }
};
}

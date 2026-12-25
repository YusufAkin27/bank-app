// Engine-independent exposure arithmetic: how bright a light has to be to look the same under another exposure.
#pragma once

#include <algorithm>
#include <cmath>

namespace BSLogic
{
struct ExposureRange
{
	/** EV100: what the eye settles on in the dark, and in a lit room. */
	float Dark = -1.f;
	float Lit = 2.f;
};

struct ExposureModel
{
	/** Lights whose strength is written in C++ were tuned for maps with this range. */
	static constexpr ExposureRange Reference = {};
	static constexpr float MiddleGrey = 0.18f;

	/** Positive compensation brightens the picture, i.e. acts like a lower EV. */
	static ExposureRange FromSettings(float MinEV, float MaxEV, float Compensation)
	{
		return { MinEV - Compensation, std::max(MinEV, MaxEV) - Compensation };
	}

	static float ScaleBetween(float MapEV, float ReferenceEV) { return std::exp2(std::clamp(MapEV - ReferenceEV, -12.f, 12.f)); }
	/** For lights that shine in the dark: torch, headlights, moon, lightning. */
	static float DarkScale(const ExposureRange& Map) { return ScaleBetween(Map.Dark, Reference.Dark); }
	/** For lamps and screens that light the room they are seen in, so the eye has adapted to them. */
	static float LitScale(const ExposureRange& Map) { return ScaleBetween(Map.Lit, Reference.Lit); }

	/** cd/m2 of a matt wall hit head-on. */
	static float WallLuminance(float Candela, float Metres, float Albedo) { return Albedo * Candela / (3.14159265f * Metres * Metres); }
	/** Stops above middle grey. EV100 to luminance as the engine does it with its default lens attenuation. */
	static float StopsAboveGrey(float Luminance, float EV) { return std::log2(Luminance / (MiddleGrey * std::exp2(EV))); }

	/** Illuminance grows with 1/d^2; cancel most, not all, of that close to a surface. */
	static float NearWallDim(float Distance, float FullDistance)
	{
		return std::pow(std::clamp(Distance / FullDistance, 0.12f, 1.f), 1.6f);
	}
};
}

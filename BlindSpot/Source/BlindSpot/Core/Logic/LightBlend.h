// Engine-independent fade between light levels that looks even to the eye.
#pragma once

#include <algorithm>
#include <cmath>

namespace BSLogic
{
/** Fades a 0..1 share of a light. The square root moves evenly, close to perceived brightness, so the dark end does not come as a jump. */
class LightBlend
{
public:
	void SetTarget(float Share, float Seconds)
	{
		To = std::sqrt(std::clamp(Share, 0.f, 1.f));
		Rate = Seconds > 0.f ? std::fabs(To - Now) / Seconds : 0.f;
		if (Rate <= 0.f) { Now = To; }
	}

	/** Moves on and returns the share. */
	float Advance(float Dt)
	{
		const float Step = Rate * std::max(Dt, 0.f);
		Now = Now < To ? std::min(To, Now + Step) : std::max(To, Now - Step);
		return Now * Now;
	}

	float GetTarget() const { return To * To; }
	bool IsBlending() const { return Now != To; }

private:
	float Now = 1.f;
	float To = 1.f;
	float Rate = 0.f;
};
}

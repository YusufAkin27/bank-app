// Detects "the player checked behind" from view yaw alone.
#pragma once

#include <algorithm>
#include <cmath>
#include <deque>

namespace BSLogic
{
class LookBackTracker
{
public:
	/** Returns true on the frame a look-back is recognised. */
	bool Tick(float Dt, float ViewYawDeg)
	{
		if (!(Dt > 0.f) || !std::isfinite(ViewYawDeg)) { return false; }
		Now += Dt;
		SinceLast += Dt;
		while (!Stamps.empty() && Now - Stamps.front() > Window) { Stamps.pop_front(); }

		if (!bInitialised)
		{
			bInitialised = true;
			Heading = Wrap(ViewYawDeg);
			return false;
		}

		const float Delta = Wrap(ViewYawDeg - Heading);
		if (bLookingBack)
		{
			BackTime += Dt;
			if (std::fabs(Delta) < ReturnAngle) { bLookingBack = false; }
			else if (BackTime > CommitSeconds)
			{
				// The player now faces this way for good; turning round again is a new look-back.
				bLookingBack = false;
				Heading = Wrap(ViewYawDeg);
			}
			return false;
		}

		if (std::fabs(Delta) >= TriggerAngle)
		{
			bLookingBack = true;
			BackTime = 0.f;
			SinceLast = 0.0;
			Stamps.push_back(Now);
			return true;
		}

		// The reference heading absorbs slow turns, so only a quick turn reaches TriggerAngle.
		const float MaxStep = FollowRate * Dt;
		Heading = Wrap(Heading + std::clamp(Delta, -MaxStep, MaxStep));
		return false;
	}

	/** Cut or teleport: the new view direction is not a look-back. */
	void ResetHeading() { bInitialised = false; bLookingBack = false; }

	float GetSecondsSinceLookBack() const { return static_cast<float>(SinceLast); }
	float GetRatePerMinute() const { return static_cast<float>(static_cast<double>(Stamps.size()) * 60.0 / Window); }
	bool IsLookingBack() const { return bLookingBack; }

private:
	static float Wrap(float A)
	{
		A = std::fmod(A + 180.f, 360.f);
		return A < 0.f ? A + 180.f : A - 180.f;
	}

	static constexpr float TriggerAngle = 110.f;
	static constexpr float ReturnAngle = 60.f;
	static constexpr float FollowRate = 55.f;     // deg/s
	static constexpr float CommitSeconds = 3.5f;
	static constexpr double Window = 60.0;

	std::deque<double> Stamps;
	double Now = 0.0;
	double SinceLast = 0.0;
	float Heading = 0.f;
	float BackTime = 0.f;
	bool bInitialised = false;
	bool bLookingBack = false;
};
}

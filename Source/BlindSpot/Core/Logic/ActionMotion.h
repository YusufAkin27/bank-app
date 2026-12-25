// Travel of the Witness during one-shot clips. The clips are exported in place, so the actor makes the turn or the step itself.
#pragma once

#include <algorithm>
#include <cmath>
#include <iterator>

namespace BSLogic
{
enum class EActionMotion : int { None, TurnLeft, TurnRight, Turn180, OpenDoor, Disappear };

struct ActionMotion
{
	/** Which turn clip fits a wanted turn, UE degrees (positive = right), -180..180. */
	static EActionMotion TurnFor(float Degrees)
	{
		const float Size = std::fabs(Degrees);
		if (Size < 55.f) { return EActionMotion::None; }
		if (Size > 135.f) { return EActionMotion::Turn180; }
		return Degrees < 0.f ? EActionMotion::TurnLeft : EActionMotion::TurnRight;
	}

	/** The clip that turns round goes over the left shoulder whatever the shorter way is. */
	static float TurnDegrees(EActionMotion Motion, float Degrees) { return Motion == EActionMotion::Turn180 && Degrees > 0.f ? Degrees - 360.f : Degrees; }

	/** Distance along the body's forward axis in cm. */
	static float ForwardCm(EActionMotion Motion)
	{
		return Motion == EActionMotion::OpenDoor ? 65.f : (Motion == EActionMotion::Disappear ? -105.f : 0.f);
	}

	/** Share of the turn or of the distance done after Time seconds; the times are the root keys of Tools/Blender/anim/clips.py. */
	static float Share(EActionMotion Motion, float Time)
	{
		static constexpr Key Left[] = { { 0.42f, 0.f }, { 1.05f, 0.533f }, { 1.80f, 1.f } };
		static constexpr Key Right[] = { { 0.40f, 0.f }, { 1.00f, 0.40f }, { 2.00f, 1.f } };
		static constexpr Key Round[] = { { 0.90f, 0.f }, { 1.70f, 0.411f }, { 2.60f, 0.856f }, { 3.25f, 1.f } };
		static constexpr Key Door[] = { { 1.75f, 0.f }, { 2.40f, 0.492f }, { 3.05f, 0.954f }, { 3.40f, 1.f } };
		static constexpr Key Back[] = { { 0.60f, 0.f }, { 1.20f, 0.210f }, { 2.50f, 0.762f }, { 3.20f, 0.990f }, { 3.60f, 1.f } };
		switch (Motion)
		{
		case EActionMotion::TurnLeft: return Curve(Left, Time);
		case EActionMotion::TurnRight: return Curve(Right, Time);
		case EActionMotion::Turn180: return Curve(Round, Time);
		case EActionMotion::OpenDoor: return Curve(Door, Time);
		case EActionMotion::Disappear: return Curve(Back, Time);
		default: return 0.f;
		}
	}

private:
	struct Key { float Time; float Value; };

	/** Monotone cubic through the keys, flat at both ends: no overshoot, no jerk at a key. */
	template <std::size_t Count>
	static float Curve(const Key (&Keys)[Count], float Time)
	{
		if (Time <= Keys[0].Time) { return Keys[0].Value; }
		if (Time >= Keys[Count - 1].Time) { return Keys[Count - 1].Value; }
		std::size_t I = 0;
		while (Time > Keys[I + 1].Time) { ++I; }
		const auto Slope = [&Keys](std::size_t A) { return (Keys[A + 1].Value - Keys[A].Value) / (Keys[A + 1].Time - Keys[A].Time); };
		// Harmonic mean of the neighbours: never more than three times the smaller one, which keeps the cubic monotone.
		const auto Tangent = [&Slope](std::size_t A) { return A == 0 || A == Count - 1 ? 0.f : 2.f * Slope(A - 1) * Slope(A) / std::max(Slope(A - 1) + Slope(A), 1e-6f); };
		const float Length = Keys[I + 1].Time - Keys[I].Time;
		const float T = (Time - Keys[I].Time) / Length;
		const float T2 = T * T;
		const float T3 = T2 * T;
		return (2.f * T3 - 3.f * T2 + 1.f) * Keys[I].Value + (T3 - 2.f * T2 + T) * Length * Tangent(I)
			+ (3.f * T2 - 2.f * T3) * Keys[I + 1].Value + (T3 - T2) * Length * Tangent(I + 1);
	}
};
}

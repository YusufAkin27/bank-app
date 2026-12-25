// Engine-independent gait model: camera bob and foot plants come from one phase, so sound and image never drift apart.
#pragma once

#include <algorithm>
#include <cmath>

namespace BSLogic
{
struct HeadBobInput
{
	float Speed = 0.f;          // cm/s on the ground plane
	float RunAlpha = 0.f;       // 0 walk, 1 run
	float CrouchAlpha = 0.f;
	float Fatigue = 0.f;        // 0..1 breath intensity
	bool bGrounded = true;
};

struct HeadBobOutput
{
	float Vertical = 0.f;       // cm
	float Lateral = 0.f;        // cm, right positive
	float Forward = 0.f;        // cm
	float Roll = 0.f;           // deg
	float Pitch = 0.f;          // deg
	float Yaw = 0.f;            // deg
	bool bFootPlant = false;
	bool bLeftFoot = false;
};

class HeadBobModel
{
public:
	/** BobScale and ShakeScale are the accessibility settings (0..1); foot plants fire even when both are 0. */
	HeadBobOutput Tick(float Dt, const HeadBobInput& In, float BobScale, float ShakeScale)
	{
		HeadBobOutput Out;
		if (!(Dt > 0.f)) { return Out; }
		Time += Dt;

		const bool bWalking = In.bGrounded && In.Speed > 12.f;
		const float TargetWeight = bWalking ? std::clamp(In.Speed / 110.f, 0.25f, 1.f) : 0.f;
		Weight += (TargetWeight - Weight) * (1.f - std::exp(-(bWalking ? 7.f : 5.f) * Dt));

		if (bWalking)
		{
			const float PreviousPhase = Phase;
			Phase += Dt * In.Speed / GetStepLength(In);
			// Integer phase = foot on the ground, which is also the lowest point of the vertical curve.
			if (std::floor(Phase) > std::floor(PreviousPhase))
			{
				Out.bFootPlant = true;
				bLeft = !bLeft;
			}
			if (Phase >= 1024.f) { Phase -= 1024.f; }
			IdleTime = 0.f;
		}
		else
		{
			IdleTime += Dt;
			// By now Weight has faded the bob out, so re-centring the phase is invisible;
			// the next walk then lands its first foot after half a step.
			if (IdleTime > 1.2f) { Phase = std::floor(Phase) + 0.5f; }
		}
		Out.bLeftFoot = bLeft;

		const float Run = std::clamp(In.RunAlpha, 0.f, 1.f);
		const float Crouch = std::clamp(In.CrouchAlpha, 0.f, 1.f);
		const float VerticalAmp = Lerp(Lerp(1.5f, 3.6f, Run), 1.0f, Crouch);
		const float LateralAmp = Lerp(Lerp(0.9f, 2.2f, Run), 1.5f, Crouch);
		const float RollAmp = Lerp(Lerp(0.28f, 0.75f, Run), 0.5f, Crouch);

		const float Arc = std::sin(Pi * (Phase - std::floor(Phase)));
		// A plain |sin| has a hard corner at the plant; the power softens it.
		const float Lift = std::pow(std::max(0.f, Arc), 1.3f);
		const float Side = (bLeft ? 1.f : -1.f) * Arc;

		const float UserBob = std::clamp(BobScale, 0.f, 1.f);
		const float Bob = UserBob * Weight;
		Out.Vertical = (Lift - 0.5f) * 2.f * VerticalAmp * Bob;
		Out.Lateral = Side * LateralAmp * Bob;
		Out.Roll = Side * RollAmp * Bob;
		Out.Pitch = -(Lift - 0.5f) * 0.35f * (1.f + Run) * Bob;

		// Chest movement while standing still, stronger when out of breath.
		const float Tired = std::clamp(In.Fatigue, 0.f, 1.f);
		BreathPhase = std::fmod(BreathPhase + Dt * Lerp(0.24f, 0.62f, Tired) * 2.f * Pi, 2.f * Pi);
		const float Breathing = UserBob * Lerp(0.22f, 0.95f, Tired);
		Out.Vertical += std::sin(BreathPhase) * Breathing;
		Out.Pitch += std::sin(BreathPhase - 0.6f) * Breathing * 0.22f;

		const float Shake = std::clamp(ShakeScale, 0.f, 1.f) * Weight * Run;
		Out.Yaw += Noise(Time * 5.1f) * 0.30f * Shake;
		Out.Pitch += Noise(Time * 6.3f + 40.f) * 0.36f * Shake;
		Out.Roll += Noise(Time * 3.7f + 80.f) * 0.42f * Shake;
		Out.Forward = Noise(Time * 4.3f + 120.f) * 0.8f * Shake;
		return Out;
	}

	static float GetStepLength(const HeadBobInput& In)
	{
		const float Upright = Lerp(72.f, 128.f, std::clamp(In.RunAlpha, 0.f, 1.f));
		return Lerp(Upright, 54.f, std::clamp(In.CrouchAlpha, 0.f, 1.f));
	}

	float GetPhase() const { return Phase; }
	/** 0..1 over two steps; 0 = the left foot touches down. */
	float GetLeftFootCycle() const { return (bLeft ? 0.f : 0.5f) + 0.5f * (Phase - std::floor(Phase)); }
	/** 0 standing .. 1 full gait. */
	float GetWeight() const { return Weight; }

	/** Smooth value noise in -1..1. */
	static float Noise(float X)
	{
		const float F = std::floor(X);
		const float T = X - F;
		const int I = static_cast<int>(F);
		return Lerp(Hash(I), Hash(I + 1), T * T * (3.f - 2.f * T));
	}

private:
	static constexpr float Pi = 3.14159265f;

	static float Lerp(float A, float B, float T) { return A + (B - A) * T; }

	static float Hash(int N)
	{
		unsigned X = static_cast<unsigned>(N) * 374761393u;
		X = (X ^ (X >> 13)) * 1274126177u;
		X ^= X >> 16;
		return static_cast<float>(X & 0xFFFFu) / 32767.5f - 1.f;
	}

	float Phase = 0.5f;
	float Weight = 0.f;
	float Time = 0.f;
	float IdleTime = 0.f;
	float BreathPhase = 0.f;
	bool bLeft = false;
};

/** Hides the vertical snap of stair steps: the eye follows the feet with a short lag. */
class StepSmoother
{
public:
	/** Returns the offset (cm) to add to the camera height. */
	float Tick(float Dt, float FeetZ, bool bGrounded)
	{
		const float Delta = FeetZ - LastFeetZ;
		LastFeetZ = FeetZ;
		if (!bValid || std::fabs(Delta) > MaxStep)
		{
			bValid = true;
			Offset = 0.f;
			return 0.f;
		}
		if (bGrounded) { Offset = std::clamp(Offset - Delta, -MaxOffset, MaxOffset); }
		if (Dt > 0.f) { Offset *= std::exp(-Rate * Dt); }
		return Offset;
	}

	void Reset() { bValid = false; Offset = 0.f; }

private:
	static constexpr float MaxStep = 60.f;      // larger jumps are teleports
	static constexpr float MaxOffset = 32.f;
	static constexpr float Rate = 11.f;
	float LastFeetZ = 0.f;
	float Offset = 0.f;
	bool bValid = false;
};
}

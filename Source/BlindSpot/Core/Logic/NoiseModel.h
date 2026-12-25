// Pure noise propagation rules. No engine types; tested in Tools/Tests.
#pragma once

#include <algorithm>
#include <cmath>

namespace BSLogic
{
	/** Same order as EBSNoiseType. */
	enum class ENoiseKind : int { Footstep, Run, Door, DoorSlam, ObjectImpact, GlassBreak, Voice, Machine, Distraction };

	struct NoiseModel
	{
		/** Audible radius in cm of a noise of the given kind at loudness 1 in a quiet interior. */
		static float FullRadius(ENoiseKind Kind)
		{
			switch (Kind)
			{
			case ENoiseKind::Footstep:     return 900.f;
			case ENoiseKind::Run:          return 1800.f;
			case ENoiseKind::Door:         return 1400.f;
			case ENoiseKind::DoorSlam:     return 3200.f;
			case ENoiseKind::ObjectImpact: return 2200.f;
			case ENoiseKind::GlassBreak:   return 3500.f;
			case ENoiseKind::Voice:        return 2000.f;
			case ENoiseKind::Machine:      return 2600.f;
			case ENoiseKind::Distraction:  return 3000.f;
			}
			return 1000.f;
		}

		static float Radius(ENoiseKind Kind, float Loudness)
		{
			return FullRadius(Kind) * std::sqrt(std::clamp(Loudness, 0.f, 1.f));
		}

		/**
		 * What a listener perceives, 0..1.
		 * Walls: solid blockers on the straight line (0..n). Masking: 0 silent interior .. 1 heavy rain next to the listener.
		 */
		static float Perceived(float Loudness, float RadiusCm, float DistanceCm, int Walls, float Masking)
		{
			if (RadiusCm <= 1.f || Loudness <= 0.f)
			{
				return 0.f;
			}
			const float Effective = RadiusCm * std::pow(0.62f, static_cast<float>(std::max(0, Walls)))
				* (1.f - 0.55f * std::clamp(Masking, 0.f, 1.f));
			if (DistanceCm >= Effective)
			{
				return 0.f;
			}
			const float Near = 1.f - DistanceCm / Effective;
			return std::clamp(std::clamp(Loudness, 0.f, 1.f) * (0.25f + 0.75f * Near), 0.f, 1.f);
		}

		/** Position error in cm when locating a sound: a faint sound is only roughly placed. */
		static float LocalisationError(float Perceived01, float DistanceCm)
		{
			const float Vague = 1.f - std::clamp(Perceived01, 0.f, 1.f);
			return std::clamp(DistanceCm * (0.04f + 0.22f * Vague), 20.f, 600.f);
		}

		/** Noise kinds that come from the world as well as from a person raise less suspicion. */
		static float SuspicionGain(ENoiseKind Kind, float Perceived01)
		{
			float Scale = 0.5f;
			switch (Kind)
			{
			case ENoiseKind::Footstep:     Scale = 0.55f; break;
			case ENoiseKind::Run:          Scale = 0.85f; break;
			case ENoiseKind::Door:         Scale = 0.50f; break;
			case ENoiseKind::DoorSlam:     Scale = 0.70f; break;
			case ENoiseKind::ObjectImpact: Scale = 0.60f; break;
			case ENoiseKind::GlassBreak:   Scale = 0.75f; break;
			case ENoiseKind::Voice:        Scale = 0.80f; break;
			case ENoiseKind::Machine:      Scale = 0.35f; break;
			case ENoiseKind::Distraction:  Scale = 0.70f; break;
			}
			return Scale * std::clamp(Perceived01, 0.f, 1.f);
		}
	};
}

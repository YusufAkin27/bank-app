// Dynamic tension. Pure C++; UBSHorrorDirector feeds it at 4 Hz.
#pragma once

#include <algorithm>

namespace BSLogic
{
	/** Same order as EBSTensionBand. */
	enum class EBand : int { Silence, Uncertain, Suspicious, Manifest, Danger };

	/** BuildUp -> Peak -> Relief -> BuildUp. Relief is mandatory after every peak. */
	enum class EPacing : int { BuildUp, Peak, Relief };

	struct TensionInputs
	{
		/** Base danger of the area, 0..1 (guard booth 0.2, ward corridor 0.8). */
		float AreaThreat = 0.4f;
		float DarknessSeconds = 0.f;
		float SecondsSinceEvent = 0.f;
		float SecondsSinceEncounter = 1000.f;
		/** Share of recent time spent running, 0..1. */
		float RunFraction = 0.f;
		/** Look-backs per minute. */
		float LookBackRate = 0.f;
		float HidingSeconds = 0.f;
		bool bFlashlightOn = true;
		float FlashlightBattery01 = 1.f;
		/** 0..1 over the chapter. */
		float StoryProgress = 0.f;
		/** Seconds in the current area. */
		float DwellSeconds = 0.f;
		bool bSafeZone = false;
		bool bBeingChased = false;
		bool bCreatureVisible = false;
	};

	struct TensionParams
	{
		float PeakThreshold = 78.f;
		/** Tension must fall to this before the relief can end. */
		float ReliefFloor = 26.f;
		float MaxPeakSeconds = 40.f;
		float MinReliefSeconds = 35.f;
		float MaxReliefSeconds = 90.f;
		float ReliefFallPerSecond = 1.9f;
		float RisePerSecond = 0.75f;
		float FallPerSecond = 0.55f;
	};

	class TensionModel
	{
	public:
		explicit TensionModel(const TensionParams& InParams = TensionParams()) : Params(InParams) {}

		float GetTension() const { return Tension; }
		EPacing GetPacing() const { return Pacing; }
		float GetPacingSeconds() const { return PacingSeconds; }
		bool IsRelief() const { return Pacing == EPacing::Relief; }

		static EBand BandOf(float Value)
		{
			if (Value < 20.f) return EBand::Silence;
			if (Value < 40.f) return EBand::Uncertain;
			if (Value < 60.f) return EBand::Suspicious;
			if (Value < 80.f) return EBand::Manifest;
			return EBand::Danger;
		}
		EBand GetBand() const { return BandOf(Tension); }

		/** Where the tension wants to settle from the player's situation alone (no events). */
		static float Target(const TensionInputs& In)
		{
			if (In.bSafeZone && !In.bBeingChased)
			{
				return 6.f;
			}
			float T = 8.f + 26.f * Clamp01(In.AreaThreat) + 12.f * Clamp01(In.StoryProgress);
			T += 14.f * Clamp01(In.DarknessSeconds / 45.f);
			// Long calm slowly builds expectation.
			T += 12.f * Clamp01((In.SecondsSinceEvent - 40.f) / 120.f);
			T += 8.f * Clamp01(In.LookBackRate / 6.f);
			T += 7.f * Clamp01(In.RunFraction);
			T += 9.f * Clamp01(In.HidingSeconds / 20.f);
			// A light in the hand calms; a dying battery does not.
			T += In.bFlashlightOn ? (In.FlashlightBattery01 < 0.2f ? 4.f : -5.f) : 5.f;
			// Memory of the last encounter fades over two minutes.
			T += 16.f * (1.f - Clamp01(In.SecondsSinceEncounter / 120.f));
			// Standing around in one place too long: the place gets old, not scarier.
			T -= 10.f * Clamp01((In.DwellSeconds - 150.f) / 180.f);
			if (In.bCreatureVisible) T = std::max(T, 72.f);
			if (In.bBeingChased) T = 100.f;
			return std::clamp(T, 0.f, 100.f);
		}

		void Update(float Dt, const TensionInputs& In)
		{
			if (Dt <= 0.f) return;
			PacingSeconds += Dt;
			const float Goal = Target(In);

			if (In.bBeingChased)
			{
				// A chase overrides pacing: it is a peak by definition.
				if (Pacing != EPacing::Peak) Enter(EPacing::Peak);
				Tension = Approach(Tension, 100.f, 14.f * Dt);
				return;
			}

			switch (Pacing)
			{
			case EPacing::BuildUp:
				Tension = Goal > Tension ? Approach(Tension, Goal, Params.RisePerSecond * Dt)
				                         : Approach(Tension, Goal, Params.FallPerSecond * Dt);
				if (Tension >= Params.PeakThreshold) Enter(EPacing::Peak);
				break;
			case EPacing::Peak:
				Tension = Approach(Tension, Goal, Params.FallPerSecond * Dt);
				if (Tension < Params.PeakThreshold - 8.f || PacingSeconds >= Params.MaxPeakSeconds) Enter(EPacing::Relief);
				break;
			case EPacing::Relief:
				Tension = Approach(Tension, std::min(Goal, Params.ReliefFloor * 0.6f), Params.ReliefFallPerSecond * Dt);
				if ((Tension <= Params.ReliefFloor && PacingSeconds >= Params.MinReliefSeconds)
					|| PacingSeconds >= Params.MaxReliefSeconds)
				{
					Enter(EPacing::BuildUp);
				}
				break;
			}
			Tension = std::clamp(Tension, 0.f, 100.f);
		}

		/** Event or script impulse. During relief a rise is damped so the breather stays a breather. */
		void AddImpulse(float Delta)
		{
			if (Pacing == EPacing::Relief && Delta > 0.f) Delta *= 0.35f;
			Tension = std::clamp(Tension + Delta, 0.f, 100.f);
			if (Pacing == EPacing::BuildUp && Tension >= Params.PeakThreshold) Enter(EPacing::Peak);
		}

		void ForceRelief() { Enter(EPacing::Relief); }
		void Restore(float InTension, EPacing InPacing, float InSeconds)
		{
			Tension = std::clamp(InTension, 0.f, 100.f);
			Pacing = InPacing;
			PacingSeconds = std::max(0.f, InSeconds);
		}

	private:
		static float Clamp01(float V) { return std::clamp(V, 0.f, 1.f); }
		static float Approach(float From, float To, float Step)
		{
			return From < To ? std::min(To, From + Step) : std::max(To, From - Step);
		}
		void Enter(EPacing Next) { Pacing = Next; PacingSeconds = 0.f; }

		TensionParams Params;
		float Tension = 10.f;
		float PacingSeconds = 0.f;
		EPacing Pacing = EPacing::BuildUp;
	};
}

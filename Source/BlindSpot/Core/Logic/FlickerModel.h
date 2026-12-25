// Fluorescent tube and lightning flash models. Pure C++: no engine types, compiled by Tools/Tests.
#pragma once

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace BSLogic
{
	class FFlickerRandom
	{
	public:
		explicit FFlickerRandom(std::uint32_t Seed = 1u) { Reseed(Seed); }
		void Reseed(std::uint32_t Seed) { State = (Seed * 2654435761u) ^ 0x9E3779B9u; if (State == 0u) { State = 1u; } }
		std::uint32_t Next()
		{
			State ^= State << 13; State ^= State >> 17; State ^= State << 5;
			return State;
		}
		float Unit() { return static_cast<float>(Next() >> 8) / 16777216.f; }
		float Range(float Min, float Max) { return Min + (Max - Min) * Unit(); }
		int RangeInt(int Min, int Max) { return Min + static_cast<int>(Next() % static_cast<std::uint32_t>(Max - Min + 1)); }

	private:
		std::uint32_t State = 1u;
	};

	enum class EFlickerMode : std::uint8_t { Steady, Faulty, Irregular, Broken };

	/**
	 * Tube brightness over time as a queue of (duration, level) segments drawn from a seeded stream, so the
	 * result does not depend on the frame rate. When flashes are reduced every segment is at least 0.45 s long,
	 * dips are shallow and the output is smoothed: brightness then never flashes more than three times a second.
	 */
	class FFlickerModel
	{
	public:
		static constexpr float Forever = 1.0e9f;

		void Configure(EFlickerMode InMode, std::uint32_t Seed, bool bInReduceFlashes)
		{
			Mode = InMode;
			bReduce = bInReduceFlashes;
			Random.Reseed(Seed);
			PowerOff();
			Level = 0.f;
		}

		void SetReduceFlashes(bool bInReduceFlashes) { bReduce = bInReduceFlashes; }

		/** bInstant skips the strike sequence (level start, loaded game). */
		void PowerOn(bool bInstant = false)
		{
			if (bPowered) { return; }
			PowerOff();
			bPowered = true;
			if (Mode == EFlickerMode::Broken)
			{
				Level = 0.f;
				PushBrokenCycle();
			}
			else if (bInstant)
			{
				Warmth = 1.f;
				Level = 1.f;
				PushLit();
				Segments.front().Level = 1.f;
			}
			else
			{
				PushStrike();
				PushLit();
			}
			EnterSegment();
		}

		void PowerOff()
		{
			bPowered = false;
			Segments.clear();
			Index = 0;
			Elapsed = 0.f;
			Warmth = 0.f;
			PendingStrikes = 0;
		}

		/** Returns brightness 0..1 after DeltaSeconds. */
		float Advance(float DeltaSeconds)
		{
			float Left = std::max(0.f, DeltaSeconds);
			while (Left > 0.f)
			{
				float Step = Left;
				bool bFinished = false;
				if (bPowered)
				{
					const float Remaining = Segments[Index].Duration - Elapsed;
					if (Remaining <= Left) { Step = std::max(0.f, Remaining); bFinished = true; }
				}
				Integrate(Step);
				Left -= Step;
				if (bFinished) { NextSegment(); }
			}
			return Level;
		}

		float GetLevel() const { return Level; }
		bool IsPowered() const { return bPowered; }

		/** Seconds during which the output stays constant; 0 while it is changing. */
		float SecondsUntilChange() const
		{
			if (std::fabs(Level - Target()) > 0.002f || (bPowered && Segments[Index].bLit && Warmth < 0.998f)) { return 0.f; }
			if (!bPowered) { return Forever; }
			return std::max(0.f, Segments[Index].Duration - Elapsed);
		}

		/** Ignition attempts since the last call; the owner plays one starter click for each. */
		int ConsumeStrikes() { const int Result = PendingStrikes; PendingStrikes = 0; return Result; }

	private:
		struct FSegment
		{
			float Duration = 0.f;
			float Level = 0.f;
			bool bStrike = false;
			bool bLit = false;
		};

		float Target() const
		{
			if (!bPowered) { return 0.f; }
			const FSegment& Segment = Segments[Index];
			return Segment.bLit ? Segment.Level * (0.8f + 0.2f * Warmth) : Segment.Level;
		}

		void Integrate(float Step)
		{
			if (Step <= 0.f) { return; }
			Elapsed += Step;
			if (bPowered && Segments[Index].bLit) { Warmth = 1.f - (1.f - Warmth) * std::exp(-Step / 1.4f); }
			// Phosphor afterglow; much slower when the player asked for fewer flashes.
			const float Tau = bReduce ? 0.3f : 0.014f;
			const float Goal = Target();
			Level = Goal + (Level - Goal) * std::exp(-Step / Tau);
			if (std::fabs(Level - Goal) < 0.0005f) { Level = Goal; }
		}

		void Push(float Duration, float InLevel, bool bStrike = false, bool bLit = false)
		{
			FSegment Segment;
			Segment.Duration = bReduce ? std::max(Duration, 0.45f) : Duration;
			Segment.Level = InLevel;
			Segment.bStrike = bStrike;
			Segment.bLit = bLit;
			Segments.push_back(Segment);
		}

		void PushStrike()
		{
			if (bReduce)
			{
				Push(0.45f, 0.05f, true);
				return;
			}
			const int Attempts = Mode == EFlickerMode::Steady ? Random.RangeInt(1, 3) : Random.RangeInt(3, 6);
			for (int Attempt = 0; Attempt < Attempts; ++Attempt)
			{
				Push(Random.Range(0.12f, 0.45f), 0.03f);
				Push(Random.Range(0.04f, 0.09f), Random.Range(0.35f, 0.8f), true);
			}
			Push(Random.Range(0.06f, 0.18f), 0.04f);
		}

		void PushLit()
		{
			switch (Mode)
			{
			case EFlickerMode::Steady:
				Push(Forever, 1.f, false, true);
				break;
			case EFlickerMode::Faulty:
				Push(Random.Range(2.f, 9.f), 1.f, false, true);
				PushBurst(Random.RangeInt(2, 6));
				break;
			default:
				Push(Random.Range(0.3f, 1.6f), Random.Range(0.75f, 1.f), false, true);
				PushBurst(Random.RangeInt(1, 5));
				if (Random.Unit() < 0.22f)
				{
					Push(Random.Range(1.2f, 4.f), bReduce ? 0.5f : 0.02f);
					if (!bReduce) { PushStrike(); }
				}
				break;
			}
		}

		void PushBurst(int Dips)
		{
			for (int Dip = 0; Dip < Dips; ++Dip)
			{
				Push(Random.Range(0.03f, 0.11f), bReduce ? Random.Range(0.65f, 0.8f) : Random.Range(0.05f, 0.4f));
				Push(Random.Range(0.03f, 0.14f), Random.Range(0.8f, 1.f), false, true);
			}
		}

		void PushBrokenCycle()
		{
			Push(Random.Range(8.f, 30.f), 0.f);
			const int Attempts = Random.RangeInt(1, 3);
			for (int Attempt = 0; Attempt < Attempts; ++Attempt)
			{
				Push(Random.Range(0.05f, 0.12f), Random.Range(0.06f, 0.15f), true);
				Push(Random.Range(0.15f, 0.4f), 0.f);
			}
		}

		void NextSegment()
		{
			Elapsed = 0.f;
			++Index;
			if (Index >= Segments.size())
			{
				Segments.clear();
				Index = 0;
				if (Mode == EFlickerMode::Broken) { PushBrokenCycle(); } else { PushLit(); }
			}
			EnterSegment();
		}

		void EnterSegment()
		{
			if (Segments[Index].bStrike) { ++PendingStrikes; }
		}

		EFlickerMode Mode = EFlickerMode::Steady;
		FFlickerRandom Random;
		std::vector<FSegment> Segments;
		std::size_t Index = 0;
		float Elapsed = 0.f;
		float Level = 0.f;
		float Warmth = 0.f;
		int PendingStrikes = 0;
		bool bPowered = false;
		bool bReduce = false;
	};

	/** Return strokes of one lightning bolt; a single soft swell when flashes are reduced. */
	class FLightningFlash
	{
	public:
		static constexpr float SpeedOfSound = 343.f;

		static float ThunderDelay(float DistanceMeters) { return std::max(0.f, DistanceMeters) / SpeedOfSound; }
		/** Brightness and loudness falloff, 1 overhead. */
		static float Falloff(float DistanceMeters) { return 1.f / (1.f + std::max(0.f, DistanceMeters) / 700.f); }

		void Begin(std::uint32_t Seed, float Strength, bool bReduceFlashes)
		{
			FFlickerRandom Random(Seed);
			Strokes.clear();
			Time = 0.f;
			bReduce = bReduceFlashes;
			Peak = std::clamp(Strength, 0.f, 1.f);
			if (bReduce)
			{
				Peak *= 0.35f;
				Length = 1.6f;
				return;
			}
			const int Count = Random.RangeInt(2, 5);
			float At = 0.f;
			for (int StrokeIndex = 0; StrokeIndex < Count; ++StrokeIndex)
			{
				FStroke Stroke;
				Stroke.At = At;
				Stroke.Amplitude = StrokeIndex == 0 ? 1.f : Random.Range(0.35f, 0.95f);
				Stroke.Decay = Random.Range(0.035f, 0.085f);
				Strokes.push_back(Stroke);
				At += Random.Range(0.045f, 0.14f);
			}
			// The last stroke carries a continuing current and fades slowly.
			Strokes.back().Decay = Random.Range(0.12f, 0.2f);
			Length = Strokes.back().At + Strokes.back().Decay * 6.f;
		}

		float Advance(float DeltaSeconds)
		{
			Time += std::max(0.f, DeltaSeconds);
			if (!IsActive()) { return 0.f; }
			if (bReduce)
			{
				const float Rise = std::min(1.f, Time / 0.3f);
				const float Fall = std::clamp((Length - Time) / (Length - 0.3f), 0.f, 1.f);
				return Peak * Rise * Rise * (3.f - 2.f * Rise) * Fall * Fall;
			}
			float Sum = 0.f;
			for (const FStroke& Stroke : Strokes)
			{
				if (Time >= Stroke.At) { Sum += Stroke.Amplitude * std::exp(-(Time - Stroke.At) / Stroke.Decay); }
			}
			return Peak * std::min(1.f, Sum);
		}

		bool IsActive() const { return Time < Length; }

	private:
		struct FStroke { float At = 0.f; float Amplitude = 0.f; float Decay = 0.05f; };
		std::vector<FStroke> Strokes;
		float Time = 0.f;
		float Length = 0.f;
		float Peak = 0.f;
		bool bReduce = false;
	};
}

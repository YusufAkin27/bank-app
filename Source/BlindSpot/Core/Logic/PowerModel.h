// Circuit supply, wall switches and travelling blackouts. Pure C++: no engine types, compiled by Tools/Tests.
#pragma once

#include <algorithm>
#include <cmath>
#include <vector>

namespace BSLogic
{
	struct FPowerPoint { double X = 0.0; double Y = 0.0; double Z = 0.0; };

	/** TKey only needs operator==; there are a handful of circuits, so a linear scan is enough. */
	template <typename TKey>
	class TPowerModel
	{
	public:
		/** Supply state. An unknown circuit is powered. */
		bool IsPowered(const TKey& Circuit) const { const FCircuit* Found = Find(Circuit); return !Found || Found->bPowered; }
		bool IsSwitchedOn(const TKey& Circuit) const { const FCircuit* Found = Find(Circuit); return !Found || Found->bSwitched; }
		/** Supplied and not switched off at the wall. */
		bool IsLive(const TKey& Circuit) const { return IsPowered(Circuit) && IsSwitchedOn(Circuit); }

		/** Setters return true when the value changed. Any supply change ends a travelling blackout. */
		bool SetPowered(const TKey& Circuit, bool bPowered)
		{
			FCircuit& Entry = FindOrAdd(Circuit);
			if (Entry.bPowered == bPowered) { return false; }
			Entry.SecondsPerMeter = 0.0;
			Entry.bPowered = bPowered;
			return true;
		}

		bool SetSwitched(const TKey& Circuit, bool bSwitched)
		{
			FCircuit& Entry = FindOrAdd(Circuit);
			if (Entry.bSwitched == bSwitched) { return false; }
			Entry.bSwitched = bSwitched;
			return true;
		}

		/** The supply drops at once; consumers follow after ShutdownDelay. No effect on a dead circuit. */
		bool BeginBlackout(const TKey& Circuit, const FPowerPoint& Origin, double SecondsPerMeter, double Now)
		{
			if (!SetPowered(Circuit, false)) { return false; }
			FCircuit& Entry = FindOrAdd(Circuit);
			Entry.Origin = Origin;
			Entry.SecondsPerMeter = std::max(0.0, SecondsPerMeter);
			Entry.StartTime = Now;
			return true;
		}

		/** Seconds until the blackout front reaches a point given in centimetres. */
		double ShutdownDelay(const TKey& Circuit, const FPowerPoint& Location, double Now) const
		{
			const FCircuit* Found = Find(Circuit);
			if (!Found || Found->bPowered || Found->SecondsPerMeter <= 0.0) { return 0.0; }
			const double Dx = Location.X - Found->Origin.X;
			const double Dy = Location.Y - Found->Origin.Y;
			const double Dz = Location.Z - Found->Origin.Z;
			const double Meters = std::sqrt(Dx * Dx + Dy * Dy + Dz * Dz) / 100.0;
			return std::max(0.0, Meters * Found->SecondsPerMeter - (Now - Found->StartTime));
		}

	private:
		struct FCircuit
		{
			TKey Id{};
			bool bPowered = true;
			bool bSwitched = true;
			FPowerPoint Origin;
			double SecondsPerMeter = 0.0;
			double StartTime = 0.0;
		};

		const FCircuit* Find(const TKey& Circuit) const
		{
			for (const FCircuit& Entry : Circuits) { if (Entry.Id == Circuit) { return &Entry; } }
			return nullptr;
		}

		FCircuit& FindOrAdd(const TKey& Circuit)
		{
			for (FCircuit& Entry : Circuits) { if (Entry.Id == Circuit) { return Entry; } }
			FCircuit Entry;
			Entry.Id = Circuit;
			Circuits.push_back(Entry);
			return Circuits.back();
		}

		std::vector<FCircuit> Circuits;
	};
}

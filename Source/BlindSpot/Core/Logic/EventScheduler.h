// Weighted horror event selection: cooldowns, occurrence limits, blocking rules, no repetition. Pure C++.
#pragma once

#include <algorithm>
#include <cmath>
#include <deque>
#include <limits>
#include <string>
#include <unordered_map>
#include <vector>

namespace BSLogic
{
	struct EventDef
	{
		std::string Id;
		/** Events of one family (all door events, all voices...) also avoid each other. */
		std::string Family;
		float MinTension = 0.f;
		float MaxTension = 100.f;
		float Weight = 1.f;
		float Cooldown = 240.f;
		/** 0 = unlimited. */
		int MaxOccurrences = 0;
		float MaxReality = 100.f;
		/** Loud stinger: limited globally. */
		bool bLoud = false;
	};

	struct EventContext
	{
		double Now = 0.0;
		float Tension = 0.f;
		float Reality = 100.f;
		bool bRelief = false;
		bool bBlocked = false;
	};

	struct SchedulerParams
	{
		float MinGapCalm = 42.f;
		float MinGapTense = 16.f;
		/** Extra silence during the mandatory relief. */
		float MinGapRelief = 60.f;
		float LoudCooldown = 170.f;
		/** The last N events are never picked again. */
		int NoRepeatWindow = 4;
		float FamilyPenalty = 0.2f;
		int FamilyWindow = 3;
		/** Loud events are not used during relief. */
		bool bNoLoudInRelief = true;
	};

	class EventScheduler
	{
	public:
		explicit EventScheduler(const SchedulerParams& InParams = SchedulerParams()) : Params(InParams) {}

		void SetEvents(std::vector<EventDef> InDefs) { Defs = std::move(InDefs); }
		const std::vector<EventDef>& GetEvents() const { return Defs; }
		const EventDef* Find(const std::string& Id) const
		{
			for (const EventDef& Def : Defs) if (Def.Id == Id) return &Def;
			return nullptr;
		}

		/** Minimum quiet time before the next event at this tension. */
		float RequiredGap(const EventContext& Ctx) const
		{
			if (Ctx.bRelief) return Params.MinGapRelief;
			const float A = std::clamp(Ctx.Tension / 80.f, 0.f, 1.f);
			return Params.MinGapCalm + (Params.MinGapTense - Params.MinGapCalm) * A;
		}

		bool IsGapOver(const EventContext& Ctx) const { return Ctx.Now - LastEventTime >= RequiredGap(Ctx); }

		/** Everything except the global gap: tension window, limits, cooldown, repetition, loudness. */
		bool IsEligible(const EventDef& Def, const EventContext& Ctx) const
		{
			if (Ctx.bBlocked || Def.Weight <= 0.f) return false;
			if (Ctx.Tension < Def.MinTension || Ctx.Tension > Def.MaxTension) return false;
			if (Ctx.Reality > Def.MaxReality) return false;
			if (Def.MaxOccurrences > 0 && GetCount(Def.Id) >= Def.MaxOccurrences) return false;
			const auto It = LastTime.find(Def.Id);
			if (It != LastTime.end() && Ctx.Now - It->second < Def.Cooldown) return false;
			const int Window = std::min<int>(Params.NoRepeatWindow, static_cast<int>(Recent.size()));
			for (int i = 0; i < Window; ++i) if (Recent[static_cast<size_t>(i)] == Def.Id) return false;
			if (Def.bLoud && ((Ctx.bRelief && Params.bNoLoudInRelief) || Ctx.Now - LastLoudTime < Params.LoudCooldown)) return false;
			return true;
		}

		float EffectiveWeight(const EventDef& Def, const EventContext& Ctx) const
		{
			float W = Def.Weight;
			// Prefer what has been seen least.
			W /= 1.f + 0.8f * static_cast<float>(GetCount(Def.Id));
			// Prefer events whose window is centred on the current tension.
			const float Mid = 0.5f * (Def.MinTension + Def.MaxTension);
			const float Half = std::max(1.f, 0.5f * (Def.MaxTension - Def.MinTension));
			W *= 1.f - 0.5f * std::clamp(std::fabs(Ctx.Tension - Mid) / Half, 0.f, 1.f);
			const int Window = std::min<int>(Params.FamilyWindow, static_cast<int>(Recent.size()));
			for (int i = 0; i < Window; ++i)
			{
				const EventDef* Old = Find(Recent[static_cast<size_t>(i)]);
				if (Old && !Def.Family.empty() && Old->Family == Def.Family) W *= Params.FamilyPenalty;
			}
			return std::max(W, 0.f);
		}

		/**
		 * Weighted pick. CanRun(def) is asked only for the drawn candidate; a refusal removes it and draws again.
		 * Rand01() returns [0,1). Returns nullptr when nothing fits.
		 */
		template <typename CanRunFn, typename RandFn>
		const EventDef* Pick(const EventContext& Ctx, CanRunFn&& CanRun, RandFn&& Rand01) const
		{
			if (Ctx.bBlocked || !IsGapOver(Ctx)) return nullptr;
			std::vector<std::pair<const EventDef*, float>> Pool;
			float Total = 0.f;
			for (const EventDef& Def : Defs)
			{
				if (!IsEligible(Def, Ctx)) continue;
				const float W = EffectiveWeight(Def, Ctx);
				if (W <= 0.f) continue;
				Pool.emplace_back(&Def, W);
				Total += W;
			}
			while (!Pool.empty())
			{
				float R = static_cast<float>(Rand01()) * Total;
				size_t Index = Pool.size() - 1;
				for (size_t i = 0; i < Pool.size(); ++i)
				{
					R -= Pool[i].second;
					if (R < 0.f) { Index = i; break; }
				}
				if (CanRun(*Pool[Index].first)) return Pool[Index].first;
				Total -= Pool[Index].second;
				Pool.erase(Pool.begin() + static_cast<std::ptrdiff_t>(Index));
			}
			return nullptr;
		}

		void MarkFired(const std::string& Id, double Now)
		{
			++Counts[Id];
			LastTime[Id] = Now;
			LastEventTime = Now;
			Recent.push_front(Id);
			while (Recent.size() > 12) Recent.pop_back();
			const EventDef* Def = Find(Id);
			if (Def && Def->bLoud) LastLoudTime = Now;
		}

		/** Scripted moments also count as "something happened". */
		void MarkExternal(double Now, bool bLoud)
		{
			LastEventTime = Now;
			if (bLoud) LastLoudTime = Now;
		}

		int GetCount(const std::string& Id) const
		{
			const auto It = Counts.find(Id);
			return It == Counts.end() ? 0 : It->second;
		}
		double GetLastEventTime() const { return LastEventTime; }
		const std::unordered_map<std::string, int>& GetCounts() const { return Counts; }
		const std::deque<std::string>& GetRecent() const { return Recent; }

		/** After a load every already used event starts on cooldown, so the reload does not replay the last scare. */
		void Restore(const std::unordered_map<std::string, int>& InCounts, double Now)
		{
			Counts = InCounts;
			LastTime.clear();
			Recent.clear();
			for (const auto& Pair : Counts) if (Pair.second > 0) LastTime[Pair.first] = Now;
			LastEventTime = Now;
			LastLoudTime = Now;
		}

	private:
		SchedulerParams Params;
		std::vector<EventDef> Defs;
		std::unordered_map<std::string, int> Counts;
		std::unordered_map<std::string, double> LastTime;
		std::deque<std::string> Recent;
		double LastEventTime = 0.0;
		double LastLoudTime = -1.0e9;
	};
}

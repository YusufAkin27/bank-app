// Decision making of the Witness. Pure C++; ABSCreatureAIController supplies the senses and executes the state.
// The brain never receives the player's position. It only knows what was seen, what was heard and how old that is.
#pragma once

#include <algorithm>
#include <cmath>
#include <limits>

namespace BSLogic
{
	/** Same order as EBSCreatureState. */
	enum class ECreature : int
	{
		Idle, Patrol, Observe, Investigate, Stalk, Search, Chase, Attack, InspectHidingSpot, Retreat, Disappear, Count
	};

	/** How a patrol leg or an idle pause is played. */
	enum class ECreatureFlavor : int { None, WatchFromAfar, WaitAtDoor, WalkPast, ListenStill };

	struct BrainSenses
	{
		float Dt = 0.1f;
		/** Line of sight and inside the sight cone right now. */
		bool bSeesPlayer = false;
		/** Only meaningful while bSeesPlayer. */
		float SeenDistance = 0.f;
		/** 0..1: light on the player, stance, distance. */
		float SightQuality = 0.f;
		/** A new noise since the last update, already attenuated. */
		bool bHeard = false;
		float HeardSuspicion = 0.f;
		/** Flashlight beam rests on the creature. */
		bool bFlashlightOnMe = false;
		/** The creature is inside the player's view and not occluded. */
		bool bVisibleToPlayer = false;
		bool bArrived = false;
		bool bPathFailed = false;
		bool bAttackInReach = false;
		bool bAttackFinished = false;
		/** The player entered a hiding spot while in sight. */
		bool bSawPlayerHide = false;
		/** The controller has rolled the evidence and wants to look into a spot. */
		bool bSpotChosen = false;
		bool bInspectionFinished = false;
		/** 0 = apparition that only watches, 1 = hunter. Set by story and tension. */
		float Aggression = 0.5f;
		/** Player is dead, in a menu, or a script owns the scene. */
		bool bHold = false;
	};

	struct BrainParams
	{
		float SuspicionDecay = 0.055f;
		float DecayDelay = 3.f;
		float ConfidenceDecay = 0.035f;
		float LoseSightSeconds = 3.5f;
		float MaxChaseSeconds = 70.f;
		float SearchSeconds = 24.f;
		float InvestigateListenSeconds = 3.5f;
		float DazzleToRetreat = 1.4f;
		float ChaseAggression = 0.35f;
		float Hysteresis = 0.14f;
		/** After a lost chase the creature does not start the next one at once. */
		float ChaseCooldown = 6.f;
	};

	struct HidingEvidence
	{
		bool bSawEnter = false;
		float SecondsSinceSawEnter = 0.f;
		bool bHeardNoise = false;
		float NoiseDistanceCm = 0.f;
		float SecondsSinceNoise = 0.f;
		bool bHasLastKnown = false;
		float LastKnownDistanceCm = 0.f;
		float SecondsSinceLastKnown = 0.f;
		int InspectionsThisSearch = 0;
		/** Scripted first chase: an unseen hide is always safe. */
		bool bMercy = false;
	};

	class CreatureBrain
	{
	public:
		explicit CreatureBrain(const BrainParams& InParams = BrainParams()) : Params(InParams) {}

		// ---- hiding spots ----------------------------------------------------------------------------------

		/** Probability of looking into one spot. Derived from evidence only and never 1. */
		static float InspectProbability(const HidingEvidence& E)
		{
			if (E.bSawEnter)
			{
				return std::clamp(0.95f - 0.02f * std::max(0.f, E.SecondsSinceSawEnter - 5.f), 0.55f, 0.95f);
			}
			if (E.bMercy) return 0.f;
			float P = 0.04f;
			if (E.bHeardNoise)
			{
				P += 0.45f * std::exp(-E.NoiseDistanceCm / 300.f) * std::exp(-E.SecondsSinceNoise / 12.f);
			}
			if (E.bHasLastKnown)
			{
				P += 0.22f * std::exp(-E.LastKnownDistanceCm / 350.f) * std::exp(-E.SecondsSinceLastKnown / 10.f);
			}
			P /= 1.f + 0.7f * static_cast<float>(std::max(0, E.InspectionsThisSearch));
			return std::clamp(P, 0.f, 0.6f);
		}

		// ---- state access ----------------------------------------------------------------------------------

		ECreature GetState() const { return State; }
		float GetStateSeconds() const { return StateSeconds; }
		float GetSuspicion() const { return Suspicion; }
		float GetConfidence() const { return Confidence; }
		float GetDazzle() const { return Dazzle; }
		bool HasLead() const { return Confidence > 0.05f; }
		bool SawHide() const { return bSawHide; }
		ECreatureFlavor GetFlavor() const { return Flavor; }

		/** Script, or the controller on ForceChase / ForceDisappear. */
		void ForceState(ECreature Next)
		{
			if (Next == ECreature::Chase)
			{
				Suspicion = 1.f;
				Confidence = 1.f;
				SinceSeen = 0.f;
				ChaseBlocked = 0.f;
			}
			else if (Next == ECreature::Disappear || Next == ECreature::Patrol || Next == ECreature::Idle)
			{
				Forget();
			}
			Enter(Next);
		}

		void Forget()
		{
			Suspicion = 0.f;
			Confidence = 0.f;
			Dazzle = 0.f;
			SinceSeen = 1000.f;
			SinceHeard = 1000.f;
			bSawHide = false;
			bLeadChecked = true;
		}

		/** Leaves Disappear. Only valid after the controller placed the hidden body at an unseen point. */
		void Wake(ECreature Next)
		{
			Forget();
			Enter(Next == ECreature::Disappear ? ECreature::Patrol : Next);
		}

		void NotifySawHide() { bSawHide = true; Confidence = 1.f; }

		// ---- update ----------------------------------------------------------------------------------------

		template <typename RandFn>
		ECreature Update(const BrainSenses& In, RandFn&& Rand01)
		{
			const float Dt = std::max(0.f, In.Dt);
			StateSeconds += Dt;
			UpdateMemory(In, Dt);

			if (State == ECreature::Disappear || In.bHold) return State;

			// Committed states first.
			if (State == ECreature::Attack)
			{
				if (In.bAttackFinished) Enter(In.bSeesPlayer ? ECreature::Chase : ECreature::Search);
				return State;
			}
			if (State == ECreature::Retreat)
			{
				// Out of sight and arrived: it may cease to be there.
				if (!In.bVisibleToPlayer && (In.bArrived || StateSeconds > 14.f)) { Forget(); Enter(ECreature::Disappear); }
				return State;
			}
			if (State == ECreature::InspectHidingSpot)
			{
				if (In.bSeesPlayer && In.bAttackInReach) { Enter(ECreature::Attack); return State; }
				if (In.bInspectionFinished || In.bPathFailed || StateSeconds > 14.f)
				{
					bSawHide = false;
					Enter(In.bSeesPlayer ? ECreature::Chase : ECreature::Search);
				}
				return State;
			}
			if (State == ECreature::Chase)
			{
				UpdateChase(In);
				return State;
			}

			// The way into a chase.
			const bool bHunter = In.Aggression >= Params.ChaseAggression;
			if (bHunter && In.bSeesPlayer && Suspicion >= 1.f && ChaseBlocked <= 0.f)
			{
				Enter(ECreature::Chase);
				return State;
			}
			if (State == ECreature::Search && In.bSpotChosen)
			{
				Enter(ECreature::InspectHidingSpot);
				return State;
			}

			// A lead was reached and listened to: decide whether it deserves a search.
			if (State == ECreature::Investigate && (In.bArrived || In.bPathFailed))
			{
				ListenSeconds += Dt;
				if (ListenSeconds >= Params.InvestigateListenSeconds)
				{
					bLeadChecked = true;
					if (Suspicion > 0.45f && bHunter) { Enter(ECreature::Search); return State; }
				}
			}

			if (StateSeconds < MinDwell(State) && !(In.bHeard && Suspicion > 0.35f)) return State;

			ECreature Best = State;
			float BestScore = -1.f;
			for (int i = 0; i < static_cast<int>(ECreature::Count); ++i)
			{
				const ECreature Candidate = static_cast<ECreature>(i);
				float S = Score(Candidate, In);
				if (S <= 0.f) continue;
				if (Candidate == State) S += Params.Hysteresis;
				if (S > BestScore) { BestScore = S; Best = Candidate; }
			}
			if (Best != State)
			{
				Enter(Best);
				Flavor = RollFlavor(Best, static_cast<float>(Rand01()));
			}
			return State;
		}

		/** Utility 0..1 of the free states. 0 = not possible now. */
		float Score(ECreature Candidate, const BrainSenses& In) const
		{
			const bool bHunter = In.Aggression >= Params.ChaseAggression;
			switch (Candidate)
			{
			case ECreature::Idle:
				// Pauses between patrol legs.
				return State == ECreature::Patrol ? 0.18f + 0.30f * Ramp(StateSeconds, 25.f, 60.f)
				                                  : 0.34f * (1.f - Ramp(StateSeconds, 4.f, 9.f));
			case ECreature::Patrol:
				return 0.30f;
			case ECreature::Observe:
				if (!In.bSeesPlayer) return State == ECreature::Observe && SinceSeen < 2.5f ? 0.40f : 0.f;
				// The apparition watches; the hunter hesitates at long range before it is sure.
				return bHunter ? 0.45f + 0.20f * Ramp(In.SeenDistance, 900.f, 2200.f)
				               : 0.72f * (1.f - Ramp(StateSeconds, 9.f, 16.f) * (State == ECreature::Observe ? 1.f : 0.f));
			case ECreature::Investigate:
				if (!HasLead() || bLeadChecked) return 0.f;
				return 0.32f + 0.42f * Suspicion;
			case ECreature::Stalk:
				if (!HasLead() || In.bVisibleToPlayer || SinceSeen > 20.f) return 0.f;
				if (In.Aggression < 0.25f) return 0.f;
				return 0.42f + 0.24f * Confidence - 0.10f * Suspicion - 0.25f * (State == ECreature::Stalk ? Ramp(StateSeconds, 15.f, 30.f) : 0.f);
			case ECreature::Search:
				if (State != ECreature::Search) return 0.f;
				return 0.80f * (1.f - Ramp(StateSeconds, 0.6f * Params.SearchSeconds, Params.SearchSeconds));
			case ECreature::Retreat:
			{
				float S = 0.f;
				if (Dazzle >= Params.DazzleToRetreat && In.Aggression < 0.7f) S = 0.95f;
				// An apparition that has been looked at long enough leaves.
				if (!bHunter && Exposure > 4.f) S = std::max(S, 0.55f + 0.10f * std::min(4.f, Exposure - 4.f));
				return S;
			}
			default:
				return 0.f;
			}
		}

	private:
		static float Ramp(float V, float A, float B) { return std::clamp((V - A) / std::max(0.001f, B - A), 0.f, 1.f); }

		static float MinDwell(ECreature S)
		{
			switch (S)
			{
			case ECreature::Idle:        return 2.0f;
			case ECreature::Patrol:      return 3.0f;
			case ECreature::Observe:     return 1.5f;
			case ECreature::Investigate: return 2.0f;
			case ECreature::Stalk:       return 3.0f;
			case ECreature::Search:      return 4.0f;
			default:                     return 0.f;
			}
		}

		static ECreatureFlavor RollFlavor(ECreature S, float R)
		{
			if (S == ECreature::Patrol)
			{
				if (R < 0.18f) return ECreatureFlavor::WaitAtDoor;
				if (R < 0.34f) return ECreatureFlavor::WalkPast;
				return ECreatureFlavor::None;
			}
			if (S == ECreature::Observe || S == ECreature::Stalk) return R < 0.5f ? ECreatureFlavor::WatchFromAfar : ECreatureFlavor::None;
			if (S == ECreature::Idle) return R < 0.5f ? ECreatureFlavor::ListenStill : ECreatureFlavor::None;
			return ECreatureFlavor::None;
		}

		/** Seconds of clear sight until certainty. */
		static float DetectionSeconds(float Distance)
		{
			return 0.35f + 2.9f * std::pow(Ramp(Distance, 250.f, 2400.f), 1.3f);
		}

		void UpdateMemory(const BrainSenses& In, float Dt)
		{
			SinceSeen += Dt;
			SinceHeard += Dt;
			ChaseBlocked = std::max(0.f, ChaseBlocked - Dt);

			if (In.bSeesPlayer)
			{
				SinceSeen = 0.f;
				Suspicion += Dt * std::clamp(In.SightQuality, 0.f, 1.f) / DetectionSeconds(In.SeenDistance);
				Confidence = std::max(Confidence, std::clamp(0.4f + 0.6f * In.SightQuality, 0.f, 1.f));
				bLeadChecked = false;
			}
			if (In.bHeard && In.HeardSuspicion > 0.f)
			{
				SinceHeard = 0.f;
				// Hearing alone never reaches certainty.
				if (Suspicion < 0.9f) Suspicion = std::min(0.9f, Suspicion + In.HeardSuspicion);
				Confidence = std::max(Confidence, std::min(0.8f, 0.25f + In.HeardSuspicion));
				bLeadChecked = false;
				ListenSeconds = 0.f;
			}
			if (In.bSawPlayerHide) { bSawHide = true; Confidence = 1.f; }

			if (std::min(SinceSeen, SinceHeard) > Params.DecayDelay)
			{
				Suspicion -= Params.SuspicionDecay * Dt;
				Confidence -= Params.ConfidenceDecay * Dt;
			}
			Suspicion = std::clamp(Suspicion, 0.f, 1.f);
			Confidence = std::clamp(Confidence, 0.f, 1.f);

			Dazzle = In.bFlashlightOnMe ? Dazzle + Dt : std::max(0.f, Dazzle - 0.5f * Dt);
			Exposure = In.bVisibleToPlayer ? Exposure + Dt : std::max(0.f, Exposure - 0.25f * Dt);
		}

		void UpdateChase(const BrainSenses& In)
		{
			if (In.bSeesPlayer && In.bAttackInReach) { Enter(ECreature::Attack); return; }
			if (bSawHide && !In.bSeesPlayer && In.bSpotChosen) { Enter(ECreature::InspectHidingSpot); return; }
			const bool bLost = SinceSeen > Params.LoseSightSeconds && (In.bArrived || In.bPathFailed || SinceSeen > 3.f * Params.LoseSightSeconds);
			const bool bTired = StateSeconds > Params.MaxChaseSeconds;
			if (bLost || bTired)
			{
				ChaseBlocked = bTired ? 2.f * Params.ChaseCooldown : Params.ChaseCooldown;
				Suspicion = std::min(Suspicion, 0.7f);
				Enter(ECreature::Search);
			}
		}

		void Enter(ECreature Next)
		{
			if (Next == State) return;
			State = Next;
			StateSeconds = 0.f;
			ListenSeconds = 0.f;
			Flavor = ECreatureFlavor::None;
			if (Next == ECreature::Retreat) { Dazzle = 0.f; Exposure = 0.f; }
			if (Next == ECreature::Search) bLeadChecked = true;
		}

		BrainParams Params;
		ECreature State = ECreature::Disappear;
		ECreatureFlavor Flavor = ECreatureFlavor::None;
		float StateSeconds = 0.f;
		float ListenSeconds = 0.f;
		float Suspicion = 0.f;
		/** How much the last known place is still worth, 0..1. */
		float Confidence = 0.f;
		float SinceSeen = 1000.f;
		float SinceHeard = 1000.f;
		float Dazzle = 0.f;
		float Exposure = 0.f;
		float ChaseBlocked = 0.f;
		bool bSawHide = false;
		bool bLeadChecked = true;
	};
}

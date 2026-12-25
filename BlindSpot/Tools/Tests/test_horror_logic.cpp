// Engine-free tests of the horror logic.
// g++ -std=c++20 -Wall -Wextra -O2 -I Source/BlindSpot Tools/Tests/test_horror_logic.cpp -o /tmp/t && /tmp/t [path/to/DT_HorrorEvents.csv]
#include "Core/Logic/ActionMotion.h"
#include "Core/Logic/CreatureBrain.h"
#include "Core/Logic/EndingResolver.h"
#include "Core/Logic/EventScheduler.h"
#include "Core/Logic/NoiseModel.h"
#include "Core/Logic/RealityModel.h"
#include "Core/Logic/TensionModel.h"
#include "Story/BSDemoFlow.h"

#include <cstdio>
#include <fstream>
#include <map>
#include <random>
#include <set>
#include <sstream>

using namespace BSLogic;

static int GFailed = 0;
static int GChecks = 0;
#define CHECK(Cond, ...) do { ++GChecks; if (!(Cond)) { ++GFailed; std::printf("  FAIL %s:%d %s | ", __FILE__, __LINE__, #Cond); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)

static std::mt19937 GRng(20081998u);
static float Rand01() { return std::uniform_real_distribution<float>(0.f, 1.f)(GRng); }

// ---------------------------------------------------------------------------------------------------- clip travel

static void TestActionMotion()
{
	using BSLogic::ActionMotion;
	using BSLogic::EActionMotion;
	CHECK(ActionMotion::TurnFor(40.f) == EActionMotion::None && ActionMotion::TurnFor(-90.f) == EActionMotion::TurnLeft, "small and left");
	CHECK(ActionMotion::TurnFor(90.f) == EActionMotion::TurnRight && ActionMotion::TurnFor(-170.f) == EActionMotion::Turn180, "right and round");
	CHECK(ActionMotion::TurnDegrees(EActionMotion::Turn180, 170.f) == -190.f && ActionMotion::TurnDegrees(EActionMotion::Turn180, -170.f) == -170.f, "always over the left shoulder");
	const EActionMotion All[] = { EActionMotion::TurnLeft, EActionMotion::TurnRight, EActionMotion::Turn180, EActionMotion::OpenDoor, EActionMotion::Disappear };
	for (const EActionMotion Motion : All)
	{
		float Last = 0.f;
		for (float Time = 0.f; Time < 4.f; Time += 1.f / 60.f)
		{
			const float Now = ActionMotion::Share(Motion, Time);
			CHECK(Now >= Last - 1e-5f && Now <= 1.00001f && Now - Last < 0.04f, "clip %d at %.2f s: %f after %f", static_cast<int>(Motion), Time, Now, Last);
			Last = Now;
		}
		CHECK(Last == 1.f, "clip %d ends at %f", static_cast<int>(Motion), Last);
	}
}

// ---------------------------------------------------------------------------------------------------- noise

static void TestNoise()
{
	std::puts("[noise]");
	const float R = NoiseModel::Radius(ENoiseKind::Run, 1.f);
	const float Near = NoiseModel::Perceived(1.f, R, 100.f, 0, 0.f);
	const float Far = NoiseModel::Perceived(1.f, R, 1500.f, 0, 0.f);
	CHECK(Near > Far && Far > 0.f, "near %.2f far %.2f", Near, Far);
	CHECK(NoiseModel::Perceived(1.f, R, 1500.f, 2, 0.f) == 0.f, "two walls must stop a run at 15 m");
	CHECK(NoiseModel::Perceived(1.f, R, 1000.f, 0, 1.f) < NoiseModel::Perceived(1.f, R, 1000.f, 0, 0.f), "rain masks");
	CHECK(NoiseModel::Radius(ENoiseKind::Footstep, 0.15f) < 400.f, "crouched step stays short");
	CHECK(NoiseModel::LocalisationError(0.1f, 1500.f) > NoiseModel::LocalisationError(0.9f, 1500.f), "faint = vague");
	for (int i = 0; i < 20000; ++i)
	{
		const float P = NoiseModel::Perceived(Rand01() * 2.f, Rand01() * 4000.f, Rand01() * 5000.f, int(Rand01() * 5), Rand01());
		if (P < 0.f || P > 1.f || std::isnan(P)) { CHECK(false, "out of range %f", P); break; }
	}
}

// ---------------------------------------------------------------------------------------------------- tension

static void TestTension()
{
	std::puts("[tension]");
	CHECK(TensionModel::BandOf(0) == EBand::Silence && TensionModel::BandOf(19.9f) == EBand::Silence, "band 0");
	CHECK(TensionModel::BandOf(20) == EBand::Uncertain && TensionModel::BandOf(40) == EBand::Suspicious, "band 1-2");
	CHECK(TensionModel::BandOf(60) == EBand::Manifest && TensionModel::BandOf(80) == EBand::Danger && TensionModel::BandOf(100) == EBand::Danger, "band 3-4");

	// Safe room settles low, dark ward corridor settles high.
	TensionInputs Safe; Safe.bSafeZone = true;
	TensionInputs Ward; Ward.AreaThreat = 0.8f; Ward.DarknessSeconds = 60.f; Ward.SecondsSinceEvent = 200.f; Ward.bFlashlightOn = false; Ward.LookBackRate = 5.f; Ward.StoryProgress = 0.6f;
	CHECK(TensionModel::Target(Safe) < 10.f, "%f", TensionModel::Target(Safe));
	CHECK(TensionModel::Target(Ward) > 55.f, "%f", TensionModel::Target(Ward));

	// Monte-Carlo: random play sessions. After every peak the tension must fall into the relief band before the next peak.
	int Peaks = 0, BadPeaks = 0, ShortRelief = 0; float LongestDanger = 0.f; double SumTimeInBand[5] = {};
	for (int Run = 0; Run < 300; ++Run)
	{
		TensionModel M;
		TensionInputs In;
		float SinceEvent = 0.f, SinceEncounter = 1000.f, Danger = 0.f, ChaseLeft = 0.f, LowestInRelief = 100.f;
		bool bWasPeak = false, bNeedRelief = false; float ReliefTime = 0.f;
		for (int Step = 0; Step < 4 * 60 * 20; ++Step)
		{
			const float Dt = 0.25f;
			SinceEvent += Dt; SinceEncounter += Dt;
			if (Step % 80 == 0)
			{
				In.AreaThreat = Rand01(); In.RunFraction = Rand01(); In.LookBackRate = Rand01() * 8.f;
				In.bFlashlightOn = Rand01() < 0.8f; In.FlashlightBattery01 = Rand01();
				In.DarknessSeconds = Rand01() < 0.4f ? Rand01() * 60.f : 0.f;
				In.HidingSeconds = Rand01() < 0.1f ? 15.f : 0.f;
			}
			In.StoryProgress = float(Step) / 4800.f;
			if (SinceEvent > 25.f && !M.IsRelief() && Rand01() < 0.02f) { M.AddImpulse(4.f + Rand01() * 14.f); SinceEvent = 0.f; }
			if (ChaseLeft <= 0.f && SinceEncounter > 240.f && Rand01() < 0.0015f) { ChaseLeft = 25.f; }
			In.bBeingChased = ChaseLeft > 0.f;
			if (In.bBeingChased) { ChaseLeft -= Dt; SinceEncounter = 0.f; }
			In.SecondsSinceEvent = SinceEvent; In.SecondsSinceEncounter = SinceEncounter;
			M.Update(Dt, In);
			CHECK(M.GetTension() >= 0.f && M.GetTension() <= 100.f, "range");
			SumTimeInBand[int(M.GetBand())] += Dt;
			const bool bPeak = M.GetPacing() == EPacing::Peak;
			if (bPeak && !bWasPeak)
			{
				++Peaks;
				// A scripted chase may interrupt a relief; anything else may not.
				if (bNeedRelief && !In.bBeingChased) ++BadPeaks;
				bNeedRelief = true; LowestInRelief = 100.f; ReliefTime = 0.f;
			}
			if (M.IsRelief()) { ReliefTime += Dt; LowestInRelief = std::min(LowestInRelief, M.GetTension()); }
			if (bNeedRelief && M.GetPacing() == EPacing::BuildUp)
			{
				if (LowestInRelief > 30.f && ReliefTime < 89.f) ++ShortRelief;
				if (ReliefTime < 34.f) ++ShortRelief;
				bNeedRelief = false;
			}
			Danger = M.GetTension() >= 80.f && !In.bBeingChased ? Danger + Dt : 0.f;
			LongestDanger = std::max(LongestDanger, Danger);
			bWasPeak = bPeak;
		}
	}
	std::printf("  peaks=%d withoutRelief=%d shortRelief=%d longestDangerOutsideChase=%.1fs bands%%:", Peaks, BadPeaks, ShortRelief, LongestDanger);
	double All = 0; for (double T : SumTimeInBand) All += T;
	for (double T : SumTimeInBand) std::printf(" %.0f", 100.0 * T / All);
	std::puts("");
	CHECK(Peaks > 100, "%d", Peaks);
	CHECK(BadPeaks == 0, "%d", BadPeaks);
	CHECK(ShortRelief == 0, "%d", ShortRelief);
	CHECK(LongestDanger < 45.f, "%f", LongestDanger);

	TensionModel C; TensionInputs ChaseIn; ChaseIn.bBeingChased = true;
	for (int i = 0; i < 40; ++i) C.Update(0.25f, ChaseIn);
	CHECK(C.GetBand() == EBand::Danger, "%f", C.GetTension());
	TensionInputs After; After.SecondsSinceEncounter = 0.f; After.AreaThreat = 0.8f;
	const float AtPeak = C.GetTension();
	for (int i = 0; i < 4 * 100; ++i) { After.SecondsSinceEncounter += 0.25f; C.Update(0.25f, After); }
	CHECK(C.GetTension() < AtPeak - 50.f, "tension falls after a chase: %f", C.GetTension());
}

// ---------------------------------------------------------------------------------------------------- scheduler

static std::vector<std::string> SplitCsv(const std::string& Line)
{
	std::vector<std::string> Out; std::string Cur; bool bQuoted = false;
	for (size_t i = 0; i < Line.size(); ++i)
	{
		const char C = Line[i];
		if (bQuoted) { if (C == '"') { if (i + 1 < Line.size() && Line[i + 1] == '"') { Cur += '"'; ++i; } else bQuoted = false; } else Cur += C; }
		else if (C == '"') bQuoted = true;
		else if (C == ',') { Out.push_back(Cur); Cur.clear(); }
		else if (C != '\r') Cur += C;
	}
	Out.push_back(Cur);
	return Out;
}

static std::vector<EventDef> LoadEvents(const char* Path)
{
	std::vector<EventDef> Defs;
	std::ifstream File(Path);
	std::string Line;
	if (!std::getline(File, Line)) return Defs;
	std::map<std::string, size_t> Col;
	const auto Head = SplitCsv(Line);
	for (size_t i = 0; i < Head.size(); ++i) Col[Head[i]] = i;
	while (std::getline(File, Line))
	{
		if (Line.empty()) continue;
		const auto F = SplitCsv(Line);
		if (F.size() != Head.size()) { CHECK(false, "column count %zu != %zu in %s", F.size(), Head.size(), Line.c_str()); continue; }
		EventDef D;
		D.Id = F[0]; D.Family = F[Col["EventClass"]];
		D.MinTension = std::stof(F[Col["MinTension"]]); D.MaxTension = std::stof(F[Col["MaxTension"]]);
		D.Weight = std::stof(F[Col["Weight"]]); D.Cooldown = std::stof(F[Col["Cooldown"]]);
		D.MaxOccurrences = std::stoi(F[Col["MaxOccurrences"]]); D.MaxReality = std::stof(F[Col["MaxReality"]]);
		D.bLoud = F[Col["Params"]].find("Loud=1") != std::string::npos;
		Defs.push_back(D);
	}
	return Defs;
}

static void TestScheduler(const char* Csv)
{
	std::puts("[scheduler]");
	std::vector<EventDef> Defs = Csv ? LoadEvents(Csv) : std::vector<EventDef>();
	if (Csv)
	{
		std::set<std::string> Unique;
		for (const EventDef& D : Defs)
		{
			CHECK(D.Id.rfind("HE_", 0) == 0, "%s", D.Id.c_str());
			CHECK(Unique.insert(D.Id).second, "duplicate %s", D.Id.c_str());
			CHECK(D.MinTension < D.MaxTension, "%s", D.Id.c_str());
		}
		CHECK(Defs.size() >= 35, "%zu rows", Defs.size());
		std::printf("  events in table: %zu\n", Defs.size());
	}
	else
	{
		for (int i = 0; i < 36; ++i)
		{
			EventDef D; D.Id = "HE_" + std::to_string(i); D.Family = "F" + std::to_string(i % 9);
			D.MinTension = float(i % 5) * 15.f; D.MaxTension = D.MinTension + 45.f; D.Cooldown = 200.f + float(i) * 5.f;
			D.MaxOccurrences = i % 4; D.bLoud = i % 6 == 0; Defs.push_back(D);
		}
	}

	size_t Fired = 0; int Immediate = 0, CooldownBroken = 0, LimitBroken = 0, LoudBroken = 0, WindowBroken = 0, GapBroken = 0;
	std::set<std::string> Seen; int SameFamilyNeighbours = 0;
	for (int Run = 0; Run < 400; ++Run)
	{
		EventScheduler S; S.SetEvents(Defs);
		std::map<std::string, double> Last; std::map<std::string, int> Count; std::vector<std::string> Order;
		double LastAny = 0.0, LastLoud = -1e9; float Tension = 10.f;
		for (double Now = 0.0; Now < 1800.0; Now += 1.0)
		{
			Tension = std::clamp(Tension + (Rand01() - 0.48f) * 5.f, 0.f, 100.f);
			EventContext Ctx; Ctx.Now = Now; Ctx.Tension = Tension; Ctx.Reality = 100.f * Rand01(); Ctx.bRelief = std::fmod(Now, 300.0) > 240.0;
			const EventDef* Pick = S.Pick(Ctx, [](const EventDef&) { return Rand01() < 0.7f; }, Rand01);
			if (!Pick) continue;
			const std::string Id = Pick->Id;
			if (!Order.empty() && Order.back() == Id) ++Immediate;
			for (size_t k = Order.size() > 4 ? Order.size() - 4 : 0; k < Order.size(); ++k) if (Order[k] == Id) ++Immediate;
			if (!Order.empty() && S.Find(Order.back())->Family == Pick->Family) ++SameFamilyNeighbours;
			if (Last.count(Id) && Now - Last[Id] < Pick->Cooldown) ++CooldownBroken;
			if (Pick->MaxOccurrences > 0 && Count[Id] >= Pick->MaxOccurrences) ++LimitBroken;
			if (Pick->bLoud && Now - LastLoud < 170.0) ++LoudBroken;
			if (Tension < Pick->MinTension || Tension > Pick->MaxTension) ++WindowBroken;
			if (Now - LastAny < 15.9) ++GapBroken;
			if (Pick->bLoud) LastLoud = Now;
			Last[Id] = Now; ++Count[Id]; LastAny = Now; Order.push_back(Id); Seen.insert(Id); ++Fired;
			S.MarkFired(Id, Now);
		}
	}
	std::printf("  fired=%zu (%.1f per 30 min) distinct=%zu/%zu sameFamilyInARow=%.1f%%\n", Fired, double(Fired) / 400.0, Seen.size(), Defs.size(), 100.0 * SameFamilyNeighbours / double(Fired));
	CHECK(Fired > 2000, "%zu", Fired);
	CHECK(Immediate == 0, "%d", Immediate);
	CHECK(CooldownBroken == 0 && LimitBroken == 0 && LoudBroken == 0 && WindowBroken == 0 && GapBroken == 0, "cd %d lim %d loud %d win %d gap %d", CooldownBroken, LimitBroken, LoudBroken, WindowBroken, GapBroken);
	CHECK(Seen.size() == Defs.size(), "every event reachable: %zu/%zu", Seen.size(), Defs.size());

	// History survives save/restore and the last scare is not replayed at once.
	EventScheduler A; A.SetEvents(Defs); A.MarkFired(Defs[0].Id, 100.0);
	EventScheduler B; B.SetEvents(Defs); B.Restore(A.GetCounts(), 5.0);
	CHECK(B.GetCount(Defs[0].Id) == 1, "count restored");
	EventContext Ctx; Ctx.Now = 30.0; Ctx.Tension = 0.5f * (Defs[0].MinTension + Defs[0].MaxTension); Ctx.Reality = 0.f;
	CHECK(!B.IsEligible(Defs[0], Ctx), "restored event is on cooldown");
}

// ---------------------------------------------------------------------------------------------------- reality / endings

static void TestReality()
{
	std::puts("[reality]");
	RealityModel M; RealityInputs Dark; Dark.bInDarkness = true;
	for (int i = 0; i < 100000; ++i) M.Update(0.25f, Dark);
	CHECK(M.Get() >= 29.f, "darkness alone never breaks the player: %f", M.Get());
	RealityInputs SafeIn; SafeIn.bSafeZone = true;
	M.Set(0.f); for (int i = 0; i < 4 * 90; ++i) M.Update(0.25f, SafeIn);
	CHECK(M.Get() > 99.f, "%f", M.Get());
	M.Loss(-5.f); CHECK(M.Get() > 99.f, "negative loss ignored");
	M.Set(10.f); CHECK(M.Tier() == ERealityTier::Broken && M.AllowsVariantSwap() && M.FalseSoundInterval() > 0.f, "tier");
	M.Set(90.f); CHECK(M.Tier() == ERealityTier::Stable && M.FalseSoundInterval() == 0.f && M.Distortion() == 0.f, "tier");
}

static void TestEndings()
{
	std::puts("[endings]");
	int Count[5] = {};
	for (int i = 0; i < 200000; ++i)
	{
		EndingInputs In;
		In.bReachedFinale = Rand01() < 0.95f;
		In.Choice = static_cast<EFinalChoice>(int(Rand01() * 3.999f));
		In.KeyDocumentsTotal = 10; In.KeyDocumentsRead = int(Rand01() * 10.999f);
		In.bFoundElifFile = Rand01() < 0.7f; In.bTapesSolved = Rand01() < 0.5f; In.bFacedWitness = Rand01() < 0.5f; In.bRestoredNames = Rand01() < 0.5f;
		In.RealityStability = Rand01() * 100.f;
		const EEnding E = EndingResolver::Resolve(In);
		++Count[int(E)];
		if (E == EEnding::Truth) CHECK(EndingResolver::HasProof(In), "truth needs proof");
		if (E == EEnding::Witness) CHECK(In.KeyDocumentsRead == 10 && In.bFacedWitness, "witness needs everything");
		if (In.bReachedFinale && In.Choice != EFinalChoice::Undecided) CHECK(E != EEnding::None, "a decided finale always ends");
	}
	std::printf("  none=%d oblivion=%d truth=%d loop=%d witness=%d\n", Count[0], Count[1], Count[2], Count[3], Count[4]);
	for (int i = 1; i < 5; ++i) CHECK(Count[i] > 0, "ending %d unreachable", i);
	CHECK(Count[4] < Count[2], "hidden ending is the rare one");
}

// ---------------------------------------------------------------------------------------------------- creature

static void TestInspectProbability()
{
	std::puts("[hiding]");
	HidingEvidence Saw; Saw.bSawEnter = true; Saw.SecondsSinceSawEnter = 2.f;
	HidingEvidence Noise; Noise.bHeardNoise = true; Noise.NoiseDistanceCm = 60.f; Noise.SecondsSinceNoise = 1.f; Noise.bHasLastKnown = true; Noise.LastKnownDistanceCm = 100.f; Noise.SecondsSinceLastKnown = 2.f;
	HidingEvidence Quiet; Quiet.bHasLastKnown = true; Quiet.LastKnownDistanceCm = 900.f; Quiet.SecondsSinceLastKnown = 15.f;
	HidingEvidence Mercy = Noise; Mercy.bMercy = true;
	int Found[4] = {}; const int N = 50000;
	const HidingEvidence* All[4] = { &Saw, &Noise, &Quiet, &Mercy };
	for (int k = 0; k < 4; ++k) for (int i = 0; i < N; ++i) if (Rand01() < CreatureBrain::InspectProbability(*All[k])) ++Found[k];
	std::printf("  found: saw=%.1f%% noise=%.1f%% quiet=%.1f%% scripted=%.1f%%\n", 100.0 * Found[0] / N, 100.0 * Found[1] / N, 100.0 * Found[2] / N, 100.0 * Found[3] / N);
	CHECK(Found[0] > N * 85 / 100 && Found[0] < N, "seen: high, never certain");
	CHECK(Found[1] > N * 30 / 100 && Found[1] <= N * 62 / 100, "noise: real risk, not certain");
	CHECK(Found[2] < N * 12 / 100 && Found[2] > 0, "quiet: small");
	CHECK(Found[3] == 0, "scripted chase: unseen hide is safe");
	HidingEvidence Second = Noise; Second.InspectionsThisSearch = 2;
	CHECK(CreatureBrain::InspectProbability(Second) < 0.5f * CreatureBrain::InspectProbability(Noise), "no locker-by-locker sweep");
}

struct FSimResult { int Found = 0, Chases = 0, Lost = 0, Attacks = 0, Transitions = 0, MaxFlips = 0, Disappeared = 0; std::set<int> States; };

/** One-dimensional corridor with a player that is seen, runs, breaks line of sight and hides. */
static FSimResult Simulate(float Aggression, bool bSeenHiding, bool bMercy, int Runs)
{
	FSimResult R;
	for (int Run = 0; Run < Runs; ++Run)
	{
		CreatureBrain B; B.Wake(ECreature::Patrol);
		bool bChased = false, bHid = false, bRolled = false, bInspecting = false, bFound = false, bEnded = false;
		float HideTime = 0.f, InspectTime = 0.f, AttackTime = 0.f;
		int FlipsInWindow = 0;
		const float SightStart = 3.f + 4.f * Rand01();
		const float HideAt = SightStart + 8.f + 3.f * Rand01();
		for (float T = 0.f; T < 120.f && !bEnded; T += 0.1f)
		{
			BrainSenses In; In.Dt = 0.1f; In.Aggression = Aggression;
			const bool bVisibleWindow = T > SightStart && T < HideAt;
			In.bSeesPlayer = bVisibleWindow; In.SeenDistance = 1200.f; In.SightQuality = 0.9f;
			In.bVisibleToPlayer = bVisibleWindow;
			In.bHeard = !bHid && T > SightStart - 1.f && int(T * 10.f) % 4 == 0; In.HeardSuspicion = 0.15f;
			if (!bHid && T >= HideAt) { bHid = true; HideTime = T; In.bSawPlayerHide = bSeenHiding; }
			In.bArrived = B.GetStateSeconds() > 5.f;
			if (B.GetState() == ECreature::Attack) { AttackTime += 0.1f; In.bAttackFinished = AttackTime > 1.8f; } else AttackTime = 0.f;
			// Controller side: one roll per spot and search.
			const bool bLooking = B.GetState() == ECreature::Search || (B.GetState() == ECreature::Chase && B.SawHide());
			if (bHid && bLooking && !bRolled && B.GetStateSeconds() > 2.f)
			{
				bRolled = true;
				HidingEvidence E; E.bSawEnter = B.SawHide(); E.SecondsSinceSawEnter = T - HideTime; E.bMercy = bMercy;
				E.bHasLastKnown = true; E.LastKnownDistanceCm = 300.f; E.SecondsSinceLastKnown = T - HideTime;
				E.bHeardNoise = true; E.NoiseDistanceCm = 200.f; E.SecondsSinceNoise = T - HideTime;
				In.bSpotChosen = bInspecting = Rand01() < CreatureBrain::InspectProbability(E);
			}
			else if (bInspecting && bLooking) In.bSpotChosen = true;
			if (B.GetState() == ECreature::InspectHidingSpot)
			{
				InspectTime += 0.1f;
				if (InspectTime > 3.f) { bFound = true; bEnded = true; }
			}
			const ECreature Old = B.GetState();
			const ECreature New = B.Update(In, Rand01);
			R.States.insert(int(New));
			if (New != Old)
			{
				++R.Transitions; ++FlipsInWindow;
				if (New == ECreature::Chase) { ++R.Chases; bChased = true; }
				if (New == ECreature::Attack) ++R.Attacks;
				if (New == ECreature::Search && bChased) ++R.Lost;
				if (New == ECreature::Disappear) ++R.Disappeared;
			}
			if (int(T * 10.f) % 100 == 0) { R.MaxFlips = std::max(R.MaxFlips, FlipsInWindow); FlipsInWindow = 0; }
			if (B.GetState() == ECreature::Disappear) bEnded = true;
		}
		if (bFound) ++R.Found;
	}
	return R;
}

static void TestBrain()
{
	std::puts("[brain]");
	const int N = 4000;
	const FSimResult Hunter = Simulate(0.8f, false, false, N);
	const FSimResult Seen = Simulate(0.8f, true, false, N);
	const FSimResult Mercy = Simulate(0.8f, false, true, N);
	const FSimResult MercySeen = Simulate(0.8f, true, true, N);
	const FSimResult Ghost = Simulate(0.1f, false, false, N);
	std::printf("  hunter: chases=%d found=%.1f%% | saw hide: found=%.1f%% | scripted: found=%.1f%% (seen %.1f%%) | apparition: chases=%d left=%d | max switches/10s=%d\n",
		Hunter.Chases, 100.0 * Hunter.Found / N, 100.0 * Seen.Found / N, 100.0 * Mercy.Found / N, 100.0 * MercySeen.Found / N, Ghost.Chases, Ghost.Disappeared, std::max({ Hunter.MaxFlips, Seen.MaxFlips, Ghost.MaxFlips }));
	CHECK(Hunter.Chases >= N * 95 / 100, "a hunter in plain view chases: %d", Hunter.Chases);
	CHECK(Hunter.Found > 0 && Hunter.Found < N / 2, "hiding is usually safe, not always: %d", Hunter.Found);
	CHECK(Seen.Found > N * 70 / 100 && Seen.Found < N, "seen while hiding: %d", Seen.Found);
	CHECK(Mercy.Found == 0, "scripted fairness: %d", Mercy.Found);
	CHECK(MercySeen.Found > N / 2, "scripted chase still punishes hiding in sight: %d", MercySeen.Found);
	CHECK(Ghost.Chases == 0 && Ghost.Attacks == 0, "an apparition never attacks");
	CHECK(Ghost.Disappeared > 0, "an apparition leaves");
	CHECK(std::max({ Hunter.MaxFlips, Seen.MaxFlips, Ghost.MaxFlips }) <= 6, "no state jitter");

	// Senses alone decide: with no evidence at all the brain never hunts.
	CreatureBrain Blind; Blind.Wake(ECreature::Patrol); std::set<int> Visited;
	for (int i = 0; i < 36000; ++i) { BrainSenses In; In.Aggression = 1.f; In.bArrived = Rand01() < 0.05f; Visited.insert(int(Blind.Update(In, Rand01))); }
	CHECK(!Visited.count(int(ECreature::Chase)) && !Visited.count(int(ECreature::Investigate)) && !Visited.count(int(ECreature::Search)) && !Visited.count(int(ECreature::Stalk)), "no clairvoyance");
	CHECK(Visited.count(int(ECreature::Idle)) && Visited.count(int(ECreature::Patrol)), "pauses between legs");

	// Noise: investigated, then forgotten.
	CreatureBrain Ears; Ears.Wake(ECreature::Patrol); bool bInvestigated = false; float ForgetTime = -1.f;
	for (int i = 0; i < 1200; ++i)
	{
		BrainSenses In; In.Aggression = 0.8f; In.bHeard = i == 50; In.HeardSuspicion = 0.4f; In.bArrived = Ears.GetState() == ECreature::Investigate && Ears.GetStateSeconds() > 6.f;
		Ears.Update(In, Rand01);
		bInvestigated |= Ears.GetState() == ECreature::Investigate;
		if (bInvestigated && ForgetTime < 0.f && Ears.GetSuspicion() <= 0.f) ForgetTime = float(i) * 0.1f - 5.f;
	}
	CHECK(bInvestigated, "a noise is investigated");
	CHECK(ForgetTime > 5.f && ForgetTime < 40.f, "memory decays: %f", ForgetTime);

	// Hearing never triggers a chase on its own.
	CreatureBrain Loud; Loud.Wake(ECreature::Patrol); bool bChase = false;
	for (int i = 0; i < 3000; ++i) { BrainSenses In; In.Aggression = 1.f; In.bHeard = true; In.HeardSuspicion = 0.5f; bChase |= Loud.Update(In, Rand01) == ECreature::Chase; }
	CHECK(!bChase, "noise alone must not start a chase");

	// Beam in the face: a cautious creature backs off, an aggressive one does not.
	for (const float Aggression : { 0.45f, 0.95f })
	{
		CreatureBrain Beam; Beam.Wake(ECreature::Patrol); bool bRetreat = false;
		for (int i = 0; i < 60; ++i) { BrainSenses In; In.Aggression = Aggression; In.bFlashlightOnMe = true; In.bVisibleToPlayer = true; bRetreat |= Beam.Update(In, Rand01) == ECreature::Retreat; }
		CHECK(bRetreat == (Aggression < 0.7f), "beam reaction at %.2f", Aggression);
	}

	// Never vanishes in plain view; a chase always ends; an attack always ends.
	CreatureBrain Gone; Gone.ForceState(ECreature::Retreat);
	for (int i = 0; i < 600; ++i) { BrainSenses In; In.bVisibleToPlayer = true; In.bArrived = true; Gone.Update(In, Rand01); }
	CHECK(Gone.GetState() == ECreature::Retreat, "stays while watched");
	{ BrainSenses In; In.bArrived = true; Gone.Update(In, Rand01); }
	CHECK(Gone.GetState() == ECreature::Disappear, "leaves once unseen");
	CreatureBrain Long; Long.ForceState(ECreature::Chase); int ChaseTicks = 0;
	while (Long.GetState() == ECreature::Chase && ChaseTicks < 10000) { BrainSenses In; In.Aggression = 1.f; In.bSeesPlayer = true; In.SeenDistance = 800.f; In.SightQuality = 1.f; Long.Update(In, Rand01); ++ChaseTicks; }
	CHECK(ChaseTicks < 800, "chase is bounded: %d", ChaseTicks);
}

// ---------------------------------------------------------------------------------------------------- demo flow

static void TestDemoFlow()
{
	std::puts("[demo flow]");
	// Flags the player (or the director on his behalf) can raise in each step. Raising the step's own flags must always lead to Done.
	bool DemoFlags::* Forest[] = { &DemoFlags::bCarStopped, &DemoFlags::bLeftCar, &DemoFlags::bHasFlashlight, &DemoFlags::bGateReached, &DemoFlags::bBoothSearched };
	bool DemoFlags::* Hospital[] = { &DemoFlags::bEnteredHospital, &DemoFlags::bRegisterRead, &DemoFlags::bSecurityReached, &DemoFlags::bHasFuse, &DemoFlags::bPowerRestored };
	auto StepFlag = [](EDemoStep S) -> bool DemoFlags::*
	{
		switch (S)
		{
		case EDemoStep::Drive: return &DemoFlags::bCarStopped;
		case EDemoStep::LeaveCar: return &DemoFlags::bLeftCar;
		case EDemoStep::GetFlashlight: return &DemoFlags::bHasFlashlight;
		case EDemoStep::FollowPath: return &DemoFlags::bGateReached;
		case EDemoStep::FindWayIn: return &DemoFlags::bBoothSearched;
		case EDemoStep::EnterSide: return &DemoFlags::bUsedSideEntrance;
		case EDemoStep::EnterHospital: return &DemoFlags::bEnteredHospital;
		case EDemoStep::ExploreLobby: return &DemoFlags::bRegisterRead;
		case EDemoStep::ReachSecurity: return &DemoFlags::bSecurityReached;
		case EDemoStep::CheckCameras: return &DemoFlags::bCameraReveal;
		case EDemoStep::FindFuse: return &DemoFlags::bHasFuse;
		case EDemoStep::RestorePower: return &DemoFlags::bPowerRestored;
		case EDemoStep::Chase: return &DemoFlags::bChaseSurvived;
		case EDemoStep::LeaveRoom: return &DemoFlags::bCorridorChanged;
		case EDemoStep::FollowPhoto: return &DemoFlags::bPhotoFound;
		case EDemoStep::Finale: return &DemoFlags::bComplete;
		default: return nullptr;
		}
	};
	int Longest = 0;
	for (int Run = 0; Run < 20000; ++Run)
	{
		DemoFlags F; bool bHospital = false; int Moves = 0; EDemoStep Last = EDemoStep::Drive; bool bBackwards = false;
		while (Moves < 60)
		{
			const EDemoStep S = DemoFlow::Resolve(F, bHospital);
			if (S == EDemoStep::Done) break;
			if (S == EDemoStep::TravelToHospital) { bHospital = true; ++Moves; continue; }
			if (static_cast<int>(S) < static_cast<int>(Last)) bBackwards = true;
			Last = S;
			// Random early action, then the step's own goal.
			if (Rand01() < 0.4f) { if (bHospital) F.*Hospital[int(Rand01() * 4.999f)] = true; else F.*Forest[int(Rand01() * 4.999f)] = true; }
			else if (bool DemoFlags::* P = StepFlag(S)) F.*P = true;
			++Moves;
		}
		CHECK(DemoFlow::Resolve(F, bHospital) == EDemoStep::Done, "stalled in step %d", int(DemoFlow::Resolve(F, bHospital)));
		CHECK(!bBackwards, "the story went backwards");
		Longest = std::max(Longest, Moves);
		if (GFailed > 20) return;
	}
	std::printf("  20000 random orders finished, longest %d moves\n", Longest);
}

int main(int Argc, char** Argv)
{
	TestActionMotion();
	TestNoise();
	TestTension();
	TestScheduler(Argc > 1 ? Argv[1] : nullptr);
	TestReality();
	TestEndings();
	TestInspectProbability();
	TestBrain();
	TestDemoFlow();
	std::printf("%d checks, %d failed\n", GChecks, GFailed);
	return GFailed ? 1 : 0;
}

// g++ -std=c++20 -Wall -Wextra -ISource/BlindSpot Tools/Tests/test_systems_logic.cpp -o /tmp/test_systems && /tmp/test_systems
#include "Core/Logic/PuzzleModels.h"
#include "Core/Logic/SaveVersioning.h"
#include "Core/Logic/SettingsModel.h"

#include <cstdio>
#include <limits>

using namespace BSLogic;

static int Checks = 0, Failures = 0;
#define CHECK(X) do { ++Checks; if (!(X)) { ++Failures; std::printf("FAIL %s:%d  %s\n", __FILE__, __LINE__, #X); } } while (0)

static void TestFuses()
{
	FusePanelModel P({ 10 });                                  // the demo panel, with the 16 A decoy
	CHECK(P.ThrowMain() == FusePanelModel::Result::Incomplete);
	CHECK(P.Exchange(0, 16) == 0);
	CHECK(P.ThrowMain() == FusePanelModel::Result::Tripped && !P.IsEnergised());
	CHECK(P.Missing(10, 0) == 1 && P.Missing(10, 1) == 0);
	CHECK(P.Exchange(0, 10) == 16);                            // wrong fuse comes back
	CHECK(P.ThrowMain() == FusePanelModel::Result::Energised);
	CHECK(P.Exchange(0, 0) == 0 && P.At(0) == 10);             // live panel refuses
	FusePanelModel Q({ 10 });
	Q.Restore(P.Serialize());
	CHECK(Q.IsEnergised() && Q.At(0) == 10);
	Q.Restore("garbage"); Q.Restore("1,2,3"); Q.Restore("");
	CHECK(Q.IsEnergised() && Q.At(0) == 10);
	Q.Restore("16,1");
	CHECK(!Q.IsEnergised());                                   // a save cannot fake a live panel
	CHECK(FusePanelModel::NextRating(0, { 16, 10 }) == 10);
	CHECK(FusePanelModel::NextRating(10, { 16 }) == 16);
	CHECK(FusePanelModel::NextRating(16, { 10 }) == 0);
	CHECK(FusePanelModel({ 10, 16, 10 }).Missing(10, 1) == 1);
	CHECK(FusePanelModel().ThrowMain() == FusePanelModel::Result::Energised);
}

static void TestGenerator()
{
	using R = GeneratorModel::Result;
	// Every reachable state must still lead to a running engine.
	for (int Bits = 0; Bits < 8; ++Bits)
	{
		for (int S = 0; S <= GeneratorModel::FloodStrokes; ++S)
		{
			GeneratorModel G; G.bFuel = Bits & 1; G.bChoke = Bits & 2; G.bIgnition = Bits & 4; G.Strokes = S;
			if (G.IsFlooded()) { if (G.bChoke) { CHECK(G.Crank() == R::Flooded); G.ToggleChoke(); } CHECK(G.Crank() == R::Cleared); }
			if (!G.bFuel) { G.ToggleFuel(); }
			if (!G.bChoke) { G.ToggleChoke(); }
			if (!G.bIgnition) { G.ToggleIgnition(); }
			while (G.Strokes < GeneratorModel::NeededStrokes) { G.Prime(); }
			CHECK(G.Crank() == R::Running && G.bRunning);
		}
	}
	GeneratorModel G;
	CHECK(G.Crank() == R::NoFuel); G.Prime(); CHECK(G.Strokes == 0);
	G.ToggleFuel(); CHECK(G.Crank() == R::NotPrimed);
	for (int I = 0; I < 3; ++I) { G.Prime(); }
	CHECK(G.Crank() == R::NoIgnition); G.ToggleIgnition(); CHECK(G.Crank() == R::Cold);
	GeneratorModel H; H.Restore(G.Serialize());
	CHECK(H.Serialize() == G.Serialize());
	H.Restore("1,1,0,1,99"); CHECK(!H.bRunning && H.Strokes == GeneratorModel::FloodStrokes);
}

static void TestKeypadRadio()
{
	KeypadModel K("3487");
	for (int T = 0; T < 3; ++T) { for (char C : { '1', '1', '1', '1' }) { K.Press(C); } }
	CHECK(K.GetFailures() == 3 && K.LockSeconds() > 0.f && !K.IsSolved());
	K.Press('9'); K.Clear();
	K.Press('3'); K.Press('4'); K.Press('8');
	CHECK(K.Press('7') == KeypadModel::Result::Accepted && K.IsSolved());
	KeypadModel K2("3487"); K2.Restore(K.Serialize()); CHECK(K2.IsSolved() && K2.GetEntry() == "3487");
	CHECK(KeypadModel().Press('1') == KeypadModel::Result::Typing);

	RadioModel R;
	CHECK(!R.OnStation() && R.Signal() < 0.01f);
	R.Tune(1071.f - 640.f + 2.f); CHECK(R.OnStation() && R.Signal() > 0.9f);
	CHECK(!R.Advance(1.f)); R.Tune(200.f); CHECK(!R.Advance(1.f) && R.Held == 0.f);
	R.Tune(-200.f); CHECK(!R.Advance(2.f)); CHECK(R.Advance(1.5f));
	RadioModel Off; Off.Target = 9000.f; Off.Tune(1e6f); CHECK(Off.OnStation());   // bad data stays reachable
	RadioModel R2; R2.Restore(R.Serialize()); CHECK(R2.bSolved);
}

static void TestArrangement()
{
	for (int Count = 2; Count <= 9; ++Count)
	{
		for (std::uint32_t Seed = 0; Seed < 200; ++Seed)
		{
			ArrangementModel A(Count, 4, Seed);
			CHECK(!A.IsSolved());
			ArrangementModel Copy(Count, 4, Seed + 1); Copy.Restore(A.Serialize());
			CHECK(Copy.Serialize() == A.Serialize());
			for (int Place = 0; Place < Count && !A.IsSolved(); ++Place)
			{
				if (A.PieceAt(Place) != Place)
				{
					int From = Place; while (A.PieceAt(From) != Place) { ++From; }
					A.Press(From); A.Press(Place);
				}
				while (A.RotationOf(Place) != 0) { A.Turn(Place); }
			}
			CHECK(A.IsSolved());
		}
	}
	ArrangementModel A(4, 1, 7);
	const std::string Before = A.Serialize();
	A.Press(2); CHECK(A.GetSelected() == 2); A.Press(2); CHECK(A.GetSelected() == -1 && A.Serialize() == Before);
	A.Restore("0,0,1,2,0,0,0,0"); CHECK(A.Serialize() == Before);
	A.Press(-1); A.Press(99); A.Turn(99); CHECK(A.Serialize() == Before);
}

static void TestWords()
{
	WordEntryModel W(U"elif");                                 // i must become İ, not I
	CHECK(W.GetAnswer() == U"EL\u0130F");
	for (int I = 0; I < W.Num(); ++I)
	{
		int Guard = 0;
		while (W.Word()[static_cast<std::size_t>(I)] != W.GetAnswer()[static_cast<std::size_t>(I)] && Guard++ < 100) { W.Spin(1); }
		CHECK(Guard < 100);
		W.MoveCursor(1);
	}
	CHECK(W.GetCursor() == 0 && W.Submit());
	WordEntryModel V(U"elif"); CHECK(!V.Submit() && V.GetFailures() == 1);
	V.Restore("0,0,0,0,2,1"); CHECK(!V.IsSolved() && V.GetFailures() == 2);
	V.Restore(W.Serialize()); CHECK(V.IsSolved());
	CHECK(!WordEntryModel(U"").Submit());
}

static void TestValvesSymbolsCircuit()
{
	ValveModel V({ 2, 0, 1 }, 3.f);
	CHECK(!V.IsSolved() && V.Drained01() == 0.f && V.IsNext(2));
	CHECK(!V.Turn(0, 10.f) && V.IsBinding(0) && V.Drained01() == 0.f);              // wrong wheel binds, water stays
	CHECK(V.Settle(0.1f, 0) == false && V.IsBinding(0));                            // held: does not spin back
	for (int I = 0; I < 100; ++I) { V.Settle(0.1f, -1); }
	CHECK(V.Opening(0) == 0.f);
	CHECK(!V.Turn(2, 1.5f) && std::fabs(V.Drained01() - 1.f / 6.f) < 1e-4f && std::fabs(V.WheelTurns(2) - 1.5f) < 1e-4f);
	ValveModel V2({ 2, 0, 1 }, 3.f); V2.Restore(V.Serialize()); CHECK(std::fabs(V2.Drained01() - V.Drained01()) < 1e-3f);
	CHECK(V2.Turn(2, 1.5f) && V2.IsOpen(2) && !V2.Turn(2, -9.f) && V2.Opening(2) == 1.f);
	V.Restore("3,99,0"); CHECK(V.IsSolved() && V.Drained01() == 1.f);
	V2.Restore("4,3,0"); V2.Restore("x"); CHECK(V2.GetOpenCount() == 1);
	for (int Seed = 0; Seed < 50; ++Seed)                                           // blind trial and error always ends
	{
		ValveModel W({ Seed % 3, (Seed + 1) % 3, (Seed + 2) % 3 }, 4.f);
		for (int Round = 0; Round < 3; ++Round) { for (int I = 0; I < 3; ++I) { W.Turn(I, 5.f); W.Settle(5.f, -1); } }
		CHECK(W.IsSolved());
	}
	ValveModel Bad({ 5, 5, 1 }, 0.f); CHECK(Bad.IsNext(0) && Bad.Turn(0, 1.f));

	SymbolMatchModel S({ 0, 0, 0 }, 6); CHECK(!S.IsSolved()); S.Rotate(0, -1); CHECK(S.IsSolved());
	SymbolMatchModel S2({ 7, -1 }, 6); CHECK(S2.TargetAt(0) == 1 && S2.TargetAt(1) == 5);
	S2.Rotate(0, 1); S2.Rotate(1, -1); CHECK(S2.IsSolved());

	// 4x3 board: E  EW SW .  /  .  .  NS .  /  .  .  NE W
	const std::vector<int> Board{ 2, 10, 12, 0, 0, 0, 5, 0, 0, 0, 3, 8 };
	for (std::uint32_t Seed = 0; Seed < 300; ++Seed)
	{
		CircuitModel C(4, Board, 0, 11, Seed);
		CHECK(!C.IsSolved());
		CircuitModel D(4, Board, 0, 11, Seed + 1); D.Restore(C.Serialize()); CHECK(D.Serialize() == C.Serialize());
		for (int I = 0; I < C.Num(); ++I) { while (C.TurnsOf(I) != 0) { C.Rotate(I); } }
		CHECK(C.IsSolved());
	}
	CHECK(!CircuitModel(4, Board, 50, 60, 1).IsSolved());
	for (int Mask = 1; Mask < 16; ++Mask) { CHECK(WireShapeOf(Mask).first != WireShape::None); }
	CHECK(WireShapeOf(0).first == WireShape::None && WireShapeOf(6) == std::make_pair(WireShape::Corner, 1) && WireShapeOf(10) == std::make_pair(WireShape::Straight, 1));
}

static void TestSaves()
{
	const std::uint8_t Text[] = { '1','2','3','4','5','6','7','8','9' };
	CHECK(Crc32(Text, 9) == 0xCBF43926u);
	const auto Header = MakeSaveHeader(Text, 9);
	std::vector<std::uint8_t> File(Header.begin(), Header.end());
	File.insert(File.end(), Text, Text + 9);
	CHECK(InspectSave(File.data(), File.size()) == SaveVerdict::Ok);
	for (std::size_t I = 0; I < File.size(); ++I)
	{
		auto Bad = File; Bad[I] ^= 0x10;
		CHECK(InspectSave(Bad.data(), Bad.size()) != SaveVerdict::Ok);
		CHECK(InspectSave(File.data(), I) != SaveVerdict::Ok);
	}
	const auto Newer = MakeSaveHeader(Text, 9, CurrentSaveVersion + 1);
	std::copy(Newer.begin(), Newer.end(), File.begin());
	CHECK(InspectSave(File.data(), File.size()) == SaveVerdict::TooNew);
	CHECK(InspectSave(nullptr, 0) == SaveVerdict::Missing);

	CHECK(ChooseSource(SaveVerdict::Ok, SaveVerdict::Ok) == SaveSource::Main);
	CHECK(ChooseSource(SaveVerdict::Corrupt, SaveVerdict::Ok) == SaveSource::Backup);
	CHECK(ChooseSource(SaveVerdict::Missing, SaveVerdict::Corrupt) == SaveSource::None);
	CHECK(!ShouldRotateBackup(SaveVerdict::Corrupt) && ShouldRotateBackup(SaveVerdict::Ok));
	CHECK((MigrationPath(1, 4) == std::vector<std::uint32_t>{ 1, 2, 3 }) && MigrationPath(2, 2).empty());
	CHECK(LatestSlot({}) == -1 && LatestSlot({ { 0, 5 }, { 2, 9 }, { 1, 7 } }) == 2);

	CHECK(CanManualSave({ true, false, false, false, false }));
	CHECK(!CanManualSave({ false, false, false, false, false }) && !CanManualSave({ true, true, false, false, false }));
	CHECK(PlanSpawn({ true, true, true, 300.f }).bDismissCreature && !PlanSpawn({ true, true, true, 9000.f }).bDismissCreature);
	CHECK(PlanSpawn({ false, true, false, 0.f }).bUseCheckpointStart && !PlanSpawn({ false, false, false, 0.f }).bUseCheckpointStart);
	CHECK(PlanSpawn({}).GraceSeconds > 0.f);
}

static void TestSettings()
{
	for (int I = 0; I < 5; ++I)
	{
		const auto P = static_cast<QualityPreset>(I);
		for (bool bRT : { false, true })
		{
			CHECK(DetectPreset(PresetLevels(P, bRT), bRT) == P);
			GraphicsLevels L = PresetLevels(P, bRT); L.Shadows = (L.Shadows + 1) % 5;
			CHECK(DetectPreset(L, bRT) == QualityPreset::Custom);
		}
	}
	CHECK(!PresetLevels(QualityPreset::Cinematic, false).bRayTracing);
	CHECK(ClampSetting(std::numeric_limits<float>::quiet_NaN(), 0.f, 1.f, 0.5f) == 0.5f && ClampSetting(9.f, 0.f, 1.f, 0.f) == 1.f);
	float V = 70.f; for (int I = 0; I < 100; ++I) { V = StepSetting(V, 1, 65.f, 100.f, 1.f); } CHECK(V == 100.f);
	V = 0.f; for (int I = 0; I < 10; ++I) { V = StepSetting(V, 1, 0.f, 1.f, 0.05f); } CHECK(std::fabs(V - 0.5f) < 1e-5f);
	CHECK(CycleIndex(0, -1, 5) == 4 && CycleIndex(4, 1, 5) == 0 && CycleIndex(3, 1, 0) == 0);

	const UpscalerSupport NoPlugins{}, OnlyFsr{ false, true, false };
	CHECK(ResolveUpscaler(Upscaler::DLSS, NoPlugins) == Upscaler::TSR && ResolveUpscaler(Upscaler::FSR, OnlyFsr) == Upscaler::FSR);
	CHECK(NextUpscaler(Upscaler::TSR, 1, NoPlugins) == Upscaler::None && NextUpscaler(Upscaler::TSR, 1, OnlyFsr) == Upscaler::FSR);
	CHECK(NextUpscaler(Upscaler::None, -1, NoPlugins) == Upscaler::TSR);
	CHECK(VolumeToGain(1.f) == 1.f && VolumeToGain(0.f) == 0.f);

	const std::u32string Lower = U"\u00E7\u0131\u011F i\u00F6\u015F\u00FC", Upper = U"\u00C7I\u011E \u0130\u00D6\u015E\u00DC";
	CHECK(ToUpper(Lower, true) == Upper && ToLower(Upper, true) == Lower);
	CHECK(ToUpper(U"continue", false) == U"CONTINUE" && ToUpper(U"devam et, kimlik", true) == U"DEVAM ET, K\u0130ML\u0130K");
}

int main()
{
	TestFuses(); TestGenerator(); TestKeypadRadio(); TestArrangement(); TestWords(); TestValvesSymbolsCircuit(); TestSaves(); TestSettings();
	std::printf("systems logic: %d checks, %d failures\n", Checks, Failures);
	return Failures ? 1 : 0;
}

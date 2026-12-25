// g++ -std=c++20 -Wall -Wextra -ISource/BlindSpot Tools/Tests/test_environment_logic.cpp -o <out> && <out>
#include "Core/Logic/DoorModel.h"
#include "Core/Logic/FlickerModel.h"
#include "Core/Logic/LightBlend.h"
#include "Core/Logic/PowerModel.h"

#include <cstdio>
#include <string>

using namespace BSLogic;

static int GChecks = 0;
static int GFailures = 0;

#define CHECK(Expression) \
	do { ++GChecks; if (!(Expression)) { ++GFailures; std::printf("FAIL %s:%d  %s\n", __FILE__, __LINE__, #Expression); } } while (false)

static bool Near(double A, double B, double Tolerance) { return std::fabs(A - B) <= Tolerance; }

static FDoorStep RunDoor(FDoorModel& Door, float Seconds, float Dt)
{
	FDoorStep Total;
	for (float Time = 0.f; Time < Seconds; Time += Dt)
	{
		const FDoorStep Step = Door.Step(Dt);
		Total.bMoved |= Step.bMoved;
		Total.bLatched |= Step.bLatched;
		Total.bUnlatched |= Step.bUnlatched;
		Total.bHitStop |= Step.bHitStop;
		Total.bArrived |= Step.bArrived;
		Total.ImpactSpeed = std::max(Total.ImpactSpeed, Step.ImpactSpeed);
	}
	return Total;
}

static void TestDoor()
{
	const FDoorParams Params;
	{
		FDoorModel Door; Door.Configure(Params);
		CHECK(Door.IsLatched() && !Door.IsAwake());
		Door.Push(40.f);
		const FDoorStep Total = RunDoor(Door, 5.f, 1.f / 60.f);
		CHECK(Total.bUnlatched && !Total.bHitStop && !Total.bLatched);
		CHECK(Door.GetTravel() > 9.f && Door.GetTravel() < 13.f);
		CHECK(!Door.IsAwake());
	}
	{
		// Same push, different frame rates.
		FDoorModel Slow; Slow.Configure(Params); Slow.Push(200.f); RunDoor(Slow, 4.f, 1.f / 30.f);
		FDoorModel Fast; Fast.Configure(Params); Fast.Push(200.f); RunDoor(Fast, 4.f, 1.f / 144.f);
		CHECK(Near(Slow.GetTravel(), Fast.GetTravel(), 0.75));
	}
	{
		FDoorModel Door; Door.Configure(Params);
		Door.DriveTo(Params.MaxTravel, 480.f);
		const FDoorStep Slam = RunDoor(Door, 2.f, 1.f / 60.f);
		CHECK(Slam.bHitStop && Slam.bArrived && Slam.ImpactSpeed > 300.f);
		CHECK(Door.GetTravel() <= Params.MaxTravel && Door.GetTravel() > 70.f);
		Door.DriveTo(0.f, 60.f);
		const FDoorStep Close = RunDoor(Door, 5.f, 1.f / 60.f);
		CHECK(Close.bLatched && Close.bArrived && Door.IsLatched() && Close.ImpactSpeed <= 61.f);
	}
	{
		FDoorModel Door; Door.Configure(Params);
		Door.DriveTo(75.f, 70.f);
		const FDoorStep Total = RunDoor(Door, 5.f, 1.f / 60.f);
		CHECK(Total.bArrived && Near(Door.GetTravel(), 75.0, 0.05) && !Door.IsAwake());
	}
	{
		// Shoving a door shut is loud, easing it shut is not.
		FDoorModel Door; Door.Configure(Params); Door.Place(60.f); Door.Push(-450.f);
		const FDoorStep Slam = RunDoor(Door, 2.f, 1.f / 60.f);
		CHECK(Slam.bLatched && Slam.ImpactSpeed > 200.f);
		Door.Place(3.f); Door.Push(-12.f);
		const FDoorStep Soft = RunDoor(Door, 2.f, 1.f / 60.f);
		CHECK(Soft.bLatched && Soft.ImpactSpeed < 15.f);
	}
	{
		FDoorModel Door; Door.Configure(Params); Door.Place(20.f); Door.Push(100.f);
		Door.Step(1.f / 60.f);
		CHECK(Door.GetTravel() > 20.f);
		Door.Reject(0.f);
		CHECK(Near(Door.GetTravel(), 20.0, 1e-4) && !Door.IsAwake());
	}
	{
		FDoorModel Door; Door.Configure(Params); Door.Push(-100.f);
		const FDoorStep Total = RunDoor(Door, 1.f, 1.f / 60.f);
		CHECK(!Total.bLatched && Door.GetTravel() == 0.f && !Door.IsAwake());
	}
	{
		// Random abuse never leaves the range or produces NaN.
		FFlickerRandom Random(77u);
		FDoorModel Door; Door.Configure(Params);
		bool bValid = true;
		for (int Frame = 0; Frame < 200000; ++Frame)
		{
			if (Random.Unit() < 0.1f) { Door.Push(Random.Range(-900.f, 900.f)); }
			if (Random.Unit() < 0.02f) { Door.DriveTo(Random.Range(-20.f, 130.f), Random.Range(0.f, 900.f)); }
			Door.Step(Random.Range(0.f, 0.08f));
			if (Random.Unit() < 0.05f) { Door.Reject(Random.Unit()); }
			bValid = bValid && std::isfinite(Door.GetTravel()) && std::isfinite(Door.GetSpeed())
				&& Door.GetTravel() >= 0.f && Door.GetTravel() <= Params.MaxTravel && std::fabs(Door.GetSpeed()) <= Params.MaxSpeed + 0.01f;
		}
		CHECK(bValid);
	}
	{
		// Every drive ends, whatever the start and target.
		bool bAllEnd = true;
		for (int From = 0; From <= 100; From += 5)
		{
			for (int To = 0; To <= 100; To += 5)
			{
				FDoorModel Door; Door.Configure(Params); Door.Place(static_cast<float>(From));
				Door.DriveTo(static_cast<float>(To), 90.f);
				RunDoor(Door, 6.f, 1.f / 50.f);
				const float Expected = static_cast<float>(To);
				// Reaching the end stop fast bounces the leaf back a little.
				const float Slack = To == 100 ? 6.f : 0.1f;
				if (Door.IsAwake() || !Near(Door.GetTravel(), Expected, Slack))
				{
					bAllEnd = false;
					std::printf("drive %d -> %d ended at %.3f\n", From, To, Door.GetTravel());
				}
			}
		}
		CHECK(bAllEnd);
	}
}

/** Largest number of flashes (a dip or rise of 10% or more and back) inside any one second window. */
static int MaxFlashesPerSecond(EFlickerMode Mode, std::uint32_t Seed, bool bReduce, float Seconds)
{
	FFlickerModel Model; Model.Configure(Mode, Seed, bReduce); Model.PowerOn();
	const float Dt = 1.f / 120.f;
	std::vector<float> Turns;
	float Extreme = Model.GetLevel();
	int Direction = 0;
	for (float Time = 0.f; Time < Seconds; Time += Dt)
	{
		const float Level = Model.Advance(Dt);
		if ((Direction > 0 && Level > Extreme) || (Direction < 0 && Level < Extreme)) { Extreme = Level; }
		if (std::fabs(Level - Extreme) >= 0.1f)
		{
			Direction = Level > Extreme ? 1 : -1;
			Extreme = Level;
			Turns.push_back(Time);
		}
	}
	int Worst = 0;
	for (std::size_t Start = 0; Start < Turns.size(); ++Start)
	{
		std::size_t End = Start;
		while (End < Turns.size() && Turns[End] - Turns[Start] < 1.f) { ++End; }
		Worst = std::max(Worst, static_cast<int>((End - Start) / 2));
	}
	return Worst;
}

static void TestFlicker()
{
	const EFlickerMode Modes[] = { EFlickerMode::Steady, EFlickerMode::Faulty, EFlickerMode::Irregular, EFlickerMode::Broken };
	{
		FFlickerModel Model; Model.Configure(EFlickerMode::Steady, 5u, false);
		CHECK(Model.Advance(1.f) == 0.f && Model.SecondsUntilChange() == FFlickerModel::Forever);
		Model.PowerOn();
		int Strikes = 0;
		for (int Frame = 0; Frame < 1200; ++Frame) { Model.Advance(1.f / 60.f); Strikes += Model.ConsumeStrikes(); }
		CHECK(Strikes >= 1 && Strikes <= 3);
		CHECK(Model.GetLevel() > 0.99f && Model.SecondsUntilChange() > 1000.f);
		Model.PowerOff();
		CHECK(Model.Advance(0.5f) < 0.01f);
	}
	{
		FFlickerModel Model; Model.Configure(EFlickerMode::Steady, 5u, false); Model.PowerOn(true);
		CHECK(Model.Advance(0.016f) > 0.99f && Model.ConsumeStrikes() == 0);
	}
	for (EFlickerMode Mode : Modes)
	{
		for (std::uint32_t Seed = 1u; Seed <= 30u; ++Seed)
		{
			// The segment sequence must not depend on the frame rate.
			FFlickerModel Slow; Slow.Configure(Mode, Seed, false); Slow.PowerOn();
			FFlickerModel Fast; Fast.Configure(Mode, Seed, false); Fast.PowerOn();
			bool bRange = true;
			for (int Frame = 0; Frame < 32 * 40; ++Frame)
			{
				const float A = Slow.Advance(1.f / 32.f);
				float B = 0.f;
				for (int Sub = 0; Sub < 4; ++Sub) { B = Fast.Advance(1.f / 128.f); }
				bRange = bRange && A >= 0.f && A <= 1.f && Near(A, B, 0.02);
			}
			CHECK(bRange);
		}
	}
	{
		double Mean[4] = {};
		const int Frames = 60 * 300;
		for (int ModeIndex = 0; ModeIndex < 4; ++ModeIndex)
		{
			FFlickerModel Model; Model.Configure(Modes[ModeIndex], 9u, false); Model.PowerOn(true);
			for (int Frame = 0; Frame < Frames; ++Frame) { Mean[ModeIndex] += Model.Advance(1.f / 60.f) / Frames; }
		}
		std::printf("mean level  steady %.3f  faulty %.3f  irregular %.3f  broken %.3f\n", Mean[0], Mean[1], Mean[2], Mean[3]);
		CHECK(Mean[0] > Mean[1] && Mean[1] > Mean[2] && Mean[2] > Mean[3]);
		CHECK(Mean[3] < 0.02);
	}
	{
		// The sleep hint must be honest: the level may not change before it expires.
		FFlickerModel Model; Model.Configure(EFlickerMode::Faulty, 3u, false); Model.PowerOn(true);
		bool bHonest = true;
		for (int Round = 0; Round < 5000; ++Round)
		{
			const float Sleep = Model.SecondsUntilChange();
			const float Before = Model.GetLevel();
			if (Sleep > 0.02f) { bHonest = bHonest && Near(Model.Advance(Sleep - 0.01f), Before, 0.003); }
			else { Model.Advance(1.f / 60.f); }
		}
		CHECK(bHonest);
	}
	{
		int Normal = 0;
		int Reduced = 0;
		for (std::uint32_t Seed = 1u; Seed <= 40u; ++Seed)
		{
			for (EFlickerMode Mode : Modes)
			{
				Normal = std::max(Normal, MaxFlashesPerSecond(Mode, Seed, false, 60.f));
				Reduced = std::max(Reduced, MaxFlashesPerSecond(Mode, Seed, true, 60.f));
			}
		}
		std::printf("worst flashes per second  normal %d  reduced %d\n", Normal, Reduced);
		CHECK(Normal > 3);
		CHECK(Reduced <= 3);
	}
}

struct FFlashStats { int Rises = 0; float Peak = 0.f; float Duration = 0.f; };

static FFlashStats Measure(FLightningFlash Flash)
{
	FFlashStats Stats;
	float Previous = 0.f;
	bool bRising = false;
	while (Flash.IsActive() && Stats.Duration < 5.f)
	{
		const float Level = Flash.Advance(1.f / 240.f);
		Stats.Duration += 1.f / 240.f;
		Stats.Peak = std::max(Stats.Peak, Level);
		if (Level > Previous + 1e-5f) { if (!bRising) { ++Stats.Rises; } bRising = true; }
		else if (Level < Previous) { bRising = false; }
		Previous = Level;
	}
	return Stats;
}

static void TestLightning()
{
	CHECK(Near(FLightningFlash::ThunderDelay(343.f), 1.0, 1e-4) && Near(FLightningFlash::ThunderDelay(1715.f), 5.0, 1e-3));
	CHECK(FLightningFlash::ThunderDelay(-5.f) == 0.f);
	CHECK(FLightningFlash::Falloff(200.f) > FLightningFlash::Falloff(3000.f));
	int MostStrokes = 0;
	for (std::uint32_t Seed = 1u; Seed <= 200u; ++Seed)
	{
		FLightningFlash Flash; Flash.Begin(Seed, 1.f, false);
		const FFlashStats Hard = Measure(Flash);
		MostStrokes = std::max(MostStrokes, Hard.Rises);
		CHECK(Hard.Rises >= 1 && Hard.Rises <= 5 && Hard.Peak > 0.85f && Hard.Peak <= 1.f && Hard.Duration < 2.f);
		Flash.Begin(Seed, 1.f, true);
		const FFlashStats Soft = Measure(Flash);
		CHECK(Soft.Rises == 1 && Soft.Peak <= 0.36f && Soft.Peak > 0.2f);
	}
	CHECK(MostStrokes >= 3);
	FLightningFlash Idle;
	CHECK(!Idle.IsActive() && Idle.Advance(0.1f) == 0.f);
}

static void TestPower()
{
	TPowerModel<std::string> Power;
	CHECK(Power.IsPowered("Unknown") && Power.IsLive("Unknown") && Power.IsSwitchedOn("Unknown"));
	CHECK(!Power.SetPowered("Ward", true));
	CHECK(Power.SetPowered("Ward", false) && !Power.IsPowered("Ward") && Power.IsPowered("Lobby"));
	CHECK(!Power.SetPowered("Ward", false));
	CHECK(Power.SetPowered("Ward", true));
	CHECK(Power.SetSwitched("Ward", false) && Power.IsPowered("Ward") && !Power.IsLive("Ward"));
	CHECK(Power.SetSwitched("Ward", true) && Power.IsLive("Ward"));

	const FPowerPoint Origin;
	CHECK(Power.BeginBlackout("Ward", Origin, 0.25, 10.0));
	CHECK(!Power.IsPowered("Ward"));
	double Previous = -1.0;
	for (int Lamp = 0; Lamp < 10; ++Lamp)
	{
		const double Delay = Power.ShutdownDelay("Ward", { Lamp * 300.0, 0.0, 0.0 }, 10.0);
		CHECK(Delay > Previous && Near(Delay, Lamp * 3.0 * 0.25, 1e-9));
		Previous = Delay;
	}
	CHECK(Near(Power.ShutdownDelay("Ward", { 0.0, 1200.0, 0.0 }, 11.0), 2.0, 1e-9));
	CHECK(Power.ShutdownDelay("Ward", { 0.0, 1200.0, 0.0 }, 100.0) == 0.0);
	// A second blackout or shutdown of a dead circuit must not disturb the front.
	CHECK(!Power.BeginBlackout("Ward", { 9999.0, 0.0, 0.0 }, 5.0, 11.0));
	CHECK(!Power.SetPowered("Ward", false));
	CHECK(Near(Power.ShutdownDelay("Ward", { 0.0, 1200.0, 0.0 }, 11.0), 2.0, 1e-9));
	CHECK(Power.SetPowered("Ward", true) && Power.ShutdownDelay("Ward", { 3000.0, 0.0, 0.0 }, 11.0) == 0.0);
}

static void TestLightBlend()
{
	LightBlend Moon;
	CHECK(Moon.Advance(1.f) == 1.f && !Moon.IsBlending());
	Moon.SetTarget(0.06f, 4.f);
	float Last = 1.f;
	float LargestStep = 0.f;
	int Frames = 0;
	while (Moon.IsBlending() && Frames < 1000)
	{
		const float Now = Moon.Advance(1.f / 60.f);
		CHECK(Now <= Last && Now >= 0.0599f);
		LargestStep = std::max(LargestStep, Last - Now);
		Last = Now;
		++Frames;
	}
	CHECK(std::abs(Frames - 240) <= 2 && LargestStep < 0.01f && Near(Last, 0.06, 1e-4));
	// Turned round half way: no jump.
	Moon.SetTarget(1.f, 4.f);
	const float Half = Moon.Advance(2.f);
	Moon.SetTarget(0.06f, 1.f);
	CHECK(Near(Moon.Advance(0.f), Half, 1e-5) && Moon.Advance(5.f) < 0.061f);
	Moon.SetTarget(1.f, 0.f);
	CHECK(Moon.Advance(0.f) == 1.f && Near(Moon.GetTarget(), 1.0, 1e-6));
}

int main()
{
	TestDoor();
	TestFlicker();
	TestLightning();
	TestPower();
	TestLightBlend();
	std::printf("environment logic: %d checks, %d failures\n", GChecks, GFailures);
	return GFailures == 0 ? 0 : 1;
}

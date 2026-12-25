// g++ -std=c++20 -Wall -Wextra -I Source/BlindSpot Tools/Tests/test_player_logic.cpp -o Tools/Tests/out/test_player_logic
#include "Core/Logic/BatteryModel.h"
#include "Core/Logic/ExposureModel.h"
#include "Core/Logic/HeadBobModel.h"
#include "Core/Logic/HealthModel.h"
#include "Core/Logic/LimbSolver.h"
#include "Core/Logic/LookBackTracker.h"
#include "Core/Logic/StaminaModel.h"
#include "Core/Logic/WadingModel.h"

#include <cstdio>
#include <vector>

using namespace BSLogic;

static int Checks = 0;
static int Failures = 0;
#define CHECK(Expr) do { ++Checks; if (!(Expr)) { ++Failures; std::printf("FAIL %s:%d  %s\n", __func__, __LINE__, #Expr); } } while (0)

static bool Near(float A, float B, float Tolerance) { return std::fabs(A - B) <= Tolerance; }

static void Stamina()
{
	StaminaModel M;
	const float Dt = 1.f / 60.f;
	float T = 0.f;
	while (!M.IsExhausted() && T < 60.f) { M.Tick(Dt, true, true, false); T += Dt; }
	CHECK(Near(T, 9.f, 0.1f));
	CHECK(!M.CanRun());
	CHECK(M.GetBreathIntensity() > 0.6f);
	CHECK(Near(M.GetRunSpeedScale(), 0.82f, 0.001f));

	// No regeneration within the delay, even with run held while exhausted.
	for (int I = 0; I < 60; ++I) { M.Tick(Dt, true, true, false); }
	CHECK(M.GetStamina01() == 0.f);

	T = 1.f;
	while (M.IsExhausted() && T < 60.f) { M.Tick(Dt, false, false, false); T += Dt; }
	CHECK(M.GetStamina01() >= 0.35f && M.GetStamina01() < 0.37f);
	CHECK(T > 5.f && T < 8.f);
	for (int I = 0; I < 60 * 30; ++I) { M.Tick(Dt, false, false, false); }
	CHECK(M.GetStamina01() == 1.f);
	CHECK(M.GetBreathIntensity() < 0.01f);

	StaminaModel Standing, Walking;
	Standing.Drain(0.8f); Walking.Drain(0.8f);
	for (int I = 0; I < 300; ++I) { Standing.Tick(Dt, false, false, false); Walking.Tick(Dt, false, true, false); }
	CHECK(Standing.GetStamina01() > Walking.GetStamina01());

	// Same result at 30 and 144 Hz.
	auto Simulate = [](float Hz)
	{
		StaminaModel S;
		for (int I = 0; I < static_cast<int>(4 * Hz); ++I) { S.Tick(1.f / Hz, true, true, false); }
		for (int I = 0; I < static_cast<int>(4 * Hz); ++I) { S.Tick(1.f / Hz, false, false, false); }
		return S.GetStamina01();
	};
	CHECK(Near(Simulate(30.f), Simulate(144.f), 0.01f));

	StaminaModel Hit;
	Hit.Drain(5.f);
	CHECK(Hit.IsExhausted() && Hit.GetStamina01() == 0.f);
	Hit.Tick(0.f, true, true, true);
	Hit.Tick(-1.f, true, true, true);
	CHECK(Hit.GetStamina01() == 0.f);
	Hit.Reset();
	CHECK(Hit.CanRun() && Hit.GetStamina01() == 1.f);
}

static void BeamColour()
{
	// Defaults of UBSFlashlightComponent. 50 mired is a clear change of warmth; the old torch (4300 -> 2300 K) made about 130.
	BatteryModel M;
	const float Full = M.GetTemperature(3200.f, 2000.f);
	M.SetCharge(0.0001f);
	const float Dying = M.GetTemperature(3200.f, 2000.f);
	std::printf("  torch %.0f K -> %.0f K, %.0f mired\n", Full, Dying, 1e6f / Dying - 1e6f / Full);
	CHECK(Full == 3200.f && 1e6f / Dying - 1e6f / Full > 100.f);
}

static void Battery()
{
	const float Dt = 1.f / 60.f;
	BatteryModel M;
	for (int I = 0; I < 600; ++I) { M.Tick(Dt, false); }
	CHECK(M.GetCharge01() == 1.f);
	CHECK(M.GetOutput() == 1.f);

	float T = 0.f;
	while (!M.IsEmpty() && T < 1000.f) { M.Tick(Dt, true); T += Dt; }
	CHECK(Near(T, 540.f, 6.f));
	CHECK(M.GetOutput() == 0.f);
	M.Reload();
	CHECK(M.GetCharge01() == 1.f && M.GetSteadyBrightness() == 1.f);

	float Previous = 0.f;
	bool bMonotonic = true;
	for (int I = 1; I <= 100; ++I)
	{
		M.SetCharge(I / 100.f);
		bMonotonic = bMonotonic && M.GetSteadyBrightness() >= Previous;
		Previous = M.GetSteadyBrightness();
	}
	CHECK(bMonotonic);
	M.SetCharge(0.001f);
	CHECK(M.GetSteadyBrightness() >= 0.22f && M.GetSteadyBrightness() < 0.3f);
	CHECK(M.GetTemperature(5200.f, 2600.f) < 3500.f);

	// Healthy battery never flickers.
	BatteryModel Good;
	bool bSteady = true;
	for (int I = 0; I < 3600; ++I) { Good.Tick(Dt, true); bSteady = bSteady && Good.GetFlicker() > 0.999f; }
	CHECK(bSteady);

	// A dying battery dips at irregular intervals but stays usable most of the time.
	BatteryParams Slow;
	Slow.LifeSeconds = 1e6f;
	BatteryModel Low(Slow, 1234u);
	Low.SetCharge(0.05f);
	std::vector<float> Dips;
	bool bWasLow = false;
	float Lit = 0.f;
	const float Duration = 120.f;
	for (float Time = 0.f; Time < Duration; Time += Dt)
	{
		Low.Tick(Dt, true);
		CHECK(Low.GetFlicker() >= 0.f && Low.GetFlicker() <= 1.0001f);
		const bool bIsLow = Low.GetFlicker() < 0.7f;
		if (bIsLow && !bWasLow) { Dips.push_back(Time); }
		bWasLow = bIsLow;
		if (Low.GetFlicker() > 0.85f) { Lit += Dt; }
	}
	CHECK(Dips.size() > 15);
	CHECK(Lit / Duration > 0.5f);
	float Mean = 0.f, Var = 0.f;
	for (size_t I = 1; I < Dips.size(); ++I) { Mean += Dips[I] - Dips[I - 1]; }
	Mean /= static_cast<float>(Dips.size() - 1);
	for (size_t I = 1; I < Dips.size(); ++I) { const float D = Dips[I] - Dips[I - 1] - Mean; Var += D * D; }
	Var /= static_cast<float>(Dips.size() - 1);
	CHECK(std::sqrt(Var) / Mean > 0.6f);

	BatteryModel Bad;
	Bad.TriggerMalfunction(2.f);
	float Lowest = 1.f;
	for (int I = 0; I < 120; ++I) { Bad.Tick(Dt, true); Lowest = std::min(Lowest, Bad.GetOutput()); }
	CHECK(Lowest < 0.4f);
	for (int I = 0; I < 60; ++I) { Bad.Tick(Dt, true); }
	CHECK(!Bad.IsMalfunctioning());
	CHECK(Bad.GetOutput() > 0.99f);
}

static void HeadBob()
{
	const float Dt = 1.f / 60.f;
	HeadBobModel M;
	HeadBobInput In;
	In.Speed = 180.f;
	int Steps = 0;
	bool bAlternates = true, bLowAtPlant = true;
	bool bLastFoot = false;
	float MaxV = 0.f;
	for (int I = 0; I < 600; ++I)
	{
		const HeadBobOutput O = M.Tick(Dt, In, 1.f, 1.f);
		MaxV = std::max(MaxV, std::fabs(O.Vertical));
		if (O.bFootPlant)
		{
			if (Steps > 0) { bAlternates = bAlternates && O.bLeftFoot != bLastFoot; }
			if (Steps > 3) { bLowAtPlant = bLowAtPlant && O.Vertical < 0.f; }
			bLastFoot = O.bLeftFoot;
			++Steps;
		}
	}
	CHECK(Steps == 25);      // 1800 cm at 72 cm per step, first plant after half a step
	CHECK(bAlternates);
	CHECK(bLowAtPlant);
	CHECK(MaxV > 1.f && MaxV < 2.5f);

	// Accessibility: no camera motion at 0, steps still land.
	HeadBobModel Off;
	In.Speed = 420.f; In.RunAlpha = 1.f; In.Fatigue = 1.f;
	float Motion = 0.f;
	Steps = 0;
	for (int I = 0; I < 300; ++I)
	{
		const HeadBobOutput O = Off.Tick(Dt, In, 0.f, 0.f);
		Motion += std::fabs(O.Vertical) + std::fabs(O.Lateral) + std::fabs(O.Forward) + std::fabs(O.Roll) + std::fabs(O.Pitch) + std::fabs(O.Yaw);
		Steps += O.bFootPlant;
	}
	CHECK(Motion == 0.f);
	CHECK(Steps == 16);

	// No jumps between frames, including start, stop and long idle.
	HeadBobModel S;
	HeadBobInput Mix;
	float Last = 0.f, MaxJump = 0.f;
	for (int I = 0; I < 60 * 30; ++I)
	{
		Mix.Speed = (I / 240) % 2 ? 0.f : 420.f;
		Mix.RunAlpha = 1.f;
		const HeadBobOutput O = S.Tick(Dt, Mix, 1.f, 1.f);
		if (I > 0) { MaxJump = std::max(MaxJump, std::fabs(O.Vertical - Last)); }
		Last = O.Vertical;
	}
	CHECK(MaxJump < 1.6f);

	Mix.bGrounded = false;
	int AirSteps = 0;
	for (int I = 0; I < 120; ++I) { AirSteps += S.Tick(Dt, Mix, 1.f, 1.f).bFootPlant; }
	CHECK(AirSteps == 0);
	CHECK(S.Tick(0.f, Mix, 1.f, 1.f).Vertical == 0.f);
}

static void Stairs()
{
	const float Dt = 1.f / 60.f;
	StepSmoother S;
	float Feet = 0.f, Previous = 0.f, MaxJump = 0.f;
	for (int I = 0; I < 300; ++I)
	{
		if (I > 10 && I % 20 == 0) { Feet += 17.f; }
		const float Eye = Feet + S.Tick(Dt, Feet, true);
		if (I > 0) { MaxJump = std::max(MaxJump, std::fabs(Eye - Previous)); }
		Previous = Eye;
	}
	CHECK(MaxJump < 5.f);
	for (int I = 0; I < 120; ++I) { Previous = S.Tick(Dt, Feet, true); }
	CHECK(Near(Previous, 0.f, 0.01f));
	CHECK(S.Tick(Dt, Feet + 500.f, true) == 0.f);
}

static void LookBack()
{
	const float Dt = 1.f / 60.f;
	auto Turn = [Dt](LookBackTracker& T, float From, float To, float Seconds)
	{
		int Count = 0;
		const int N = static_cast<int>(Seconds / Dt);
		for (int I = 1; I <= N; ++I) { Count += T.Tick(Dt, From + (To - From) * I / N); }
		return Count;
	};
	auto Hold = [Dt](LookBackTracker& T, float Yaw, float Seconds)
	{
		int Count = 0;
		for (int I = 0; I < static_cast<int>(Seconds / Dt); ++I) { Count += T.Tick(Dt, Yaw); }
		return Count;
	};

	LookBackTracker A;
	CHECK(Hold(A, 170.f, 2.f) == 0);
	CHECK(Turn(A, 170.f, 340.f, 0.5f) == 1);        // crosses the +-180 seam
	CHECK(A.GetSecondsSinceLookBack() < 0.5f);
	CHECK(Hold(A, 340.f, 1.f) == 0);
	CHECK(Turn(A, 340.f, 170.f, 0.5f) == 0);        // the return is not a second one
	CHECK(A.GetRatePerMinute() == 1.f);
	CHECK(Hold(A, 170.f, 10.f) == 0);
	CHECK(A.GetSecondsSinceLookBack() > 10.f);

	LookBackTracker Slow;
	CHECK(Turn(Slow, 0.f, 360.f, 9.f) == 0);
	LookBackTracker Corner;
	CHECK(Turn(Corner, 0.f, 90.f, 0.3f) == 0);

	LookBackTracker Commit;
	Hold(Commit, 0.f, 1.f);
	CHECK(Turn(Commit, 0.f, 180.f, 0.6f) == 1);
	CHECK(Hold(Commit, 180.f, 6.f) == 0);
	CHECK(Turn(Commit, 180.f, 0.f, 0.6f) == 1);
	CHECK(Commit.GetRatePerMinute() == 2.f);
	CHECK(Hold(Commit, 0.f, 70.f) == 0);
	CHECK(Commit.GetRatePerMinute() == 0.f);

	LookBackTracker Cut;
	Hold(Cut, 0.f, 1.f);
	Cut.ResetHeading();
	CHECK(Hold(Cut, 180.f, 1.f) == 0);
}

static void Health()
{
	HealthModel H;
	CHECK(H.ApplyDamage(35.f) == 35.f);
	CHECK(H.GetHitPulse() == 1.f);
	CHECK(H.ApplyDamage(35.f) == 0.f);
	H.Tick(1.f);
	CHECK(H.ApplyDamage(35.f) == 35.f);
	CHECK(H.GetInjury01() > 0.5f);
	H.Tick(9.f);
	CHECK(Near(H.GetValue(), 30.f, 0.01f));
	H.Tick(10.f);
	CHECK(Near(H.GetValue(), 52.f, 0.01f));
	CHECK(Near(H.ApplyDamage(500.f), 52.f, 0.01f));
	CHECK(H.IsDead() && H.GetValue() == 0.f);
	H.Tick(100.f); H.Heal(50.f);
	CHECK(H.IsDead());
	H.SetValue(400.f);
	CHECK(H.GetValue() == 100.f && H.GetInjury01() == 0.f);
	CHECK(H.ApplyDamage(-5.f) == 0.f);
}

static void Wading()
{
	CHECK(WadingModel::SpeedScale(0.f) == 1.f);
	CHECK(WadingModel::SpeedScale(3.f) == 1.f);
	CHECK(Near(WadingModel::SpeedScale(60.f), 0.45f, 0.001f));
	bool bMonotonic = true;
	for (int D = 1; D <= 80; ++D)
	{
		bMonotonic = bMonotonic && WadingModel::SpeedScale(static_cast<float>(D)) <= WadingModel::SpeedScale(D - 1.f)
			&& WadingModel::NoiseScale(static_cast<float>(D)) >= WadingModel::NoiseScale(D - 1.f);
	}
	CHECK(bMonotonic);
	CHECK(WadingModel::NoiseScale(0.f) == 1.f && WadingModel::NoiseScale(60.f) == 2.f);
	CHECK(WadingModel::CanRun(10.f) && !WadingModel::CanRun(50.f));
}

static void Limbs()
{
	bool bLengths = true, bReached = true, bPole = true;
	for (int I = 0; I < 400; ++I)
	{
		const Vec3 Hip{ 10.0, 0.0, 90.0 };
		const Vec3 Target{ 10.0 + 5.0 * std::sin(I * 0.7), 40.0 * std::sin(I * 0.31), 8.0 + 30.0 * std::fabs(std::sin(I * 0.13)) };
		const LimbSolution S = LimbSolver::Solve(Hip, Target, 43.0, 44.0, { 0.0, 1.0, 0.0 });
		bLengths = bLengths && std::fabs((S.Joint - Hip).Length() - 43.0) < 1e-3 && std::fabs((S.End - S.Joint).Length() - 44.0) < 1e-3;
		if ((Target - Hip).Length() < 86.0) { bReached = bReached && (S.End - Target).Length() < 1e-3; }
		const Vec3 Middle = Hip + (S.End - Hip) * 0.5;
		bPole = bPole && S.Joint.Y >= Middle.Y - 1.0;
	}
	CHECK(bLengths);
	CHECK(bReached);
	CHECK(bPole);

	// Out of reach, zero distance and pole parallel to the limb stay finite.
	const LimbSolution Far = LimbSolver::Solve({}, { 0.0, 0.0, -500.0 }, 40.0, 40.0, { 0.0, 0.0, 1.0 });
	CHECK(std::isfinite(Far.Joint.X) && std::fabs(Far.End.Length() - 79.84) < 0.01);
	const LimbSolution Zero = LimbSolver::Solve({}, {}, 40.0, 35.0, { 0.0, 1.0, 0.0 });
	CHECK(std::isfinite(Zero.Joint.X) && std::isfinite(Zero.End.Z));

	// The foot path is continuous and the planted foot moves back exactly as fast as the body moves forward.
	for (const float Run : { 0.f, 1.f })
	{
		float MaxJump = 0.f;
		FootOffset Last = LimbSolver::FootPath(0.f, Run);
		for (int I = 1; I <= 1000; ++I)
		{
			const FootOffset Now = LimbSolver::FootPath(I / 1000.f, Run);
			MaxJump = std::max(MaxJump, std::fabs(Now.Along - Last.Along) + std::fabs(Now.Lift - Last.Lift));
			Last = Now;
		}
		CHECK(MaxJump < 0.02f);
		const float Step = 100.f;
		const float Slide = (LimbSolver::FootPath(0.05f, Run).Along - LimbSolver::FootPath(0.15f, Run).Along) * LimbSolver::HalfStride(Step, Run);
		CHECK(Near(Slide, 0.1f * 2.f * Step, 0.01f));
	}

	HeadBobModel Gait;
	HeadBobInput In;
	In.Speed = 180.f;
	bool bCycle = true;
	for (int I = 0; I < 400; ++I)
	{
		const HeadBobOutput O = Gait.Tick(1.f / 60.f, In, 1.f, 1.f);
		if (O.bFootPlant)
		{
			const float C = Gait.GetLeftFootCycle();
			bCycle = bCycle && (O.bLeftFoot ? C < 0.05f : (C >= 0.5f && C < 0.55f));
		}
	}
	CHECK(bCycle);
}

static void Exposure()
{
	using E = ExposureModel;
	// Maps with the reference range, and maps without a volume, stay as they are.
	CHECK(E::DarkScale(E::Reference) == 1.f && E::LitScale(E::Reference) == 1.f);
	CHECK(Near(E::ScaleBetween(3.f, 1.f), 4.f, 1e-4f) && Near(E::ScaleBetween(-2.f, 1.f), 0.125f, 1e-5f));
	CHECK(E::ScaleBetween(1000.f, 0.f) == 4096.f);
	// One stop of compensation is one EV less; a reversed range does not flip.
	CHECK(E::FromSettings(5.f, 6.f, 1.f).Dark == 4.f && E::FromSettings(5.f, 6.f, 1.f).Lit == 5.f);
	CHECK(E::FromSettings(5.f, 4.f, 0.f).Lit == 5.f);

	// The torch (defaults of UBSFlashlightComponent) on a wall of albedo 0.3, over the whole hospital range.
	const ExposureRange Hospital = E::FromSettings(4.7f, 5.2f, 0.f);
	const float Core = 95.f * E::DarkScale(Hospital);
	std::printf("  torch at EV100 4.7..5.2: x%.1f = %.0f cd, spill %.0f cd; lit rooms x%.1f\n", E::DarkScale(Hospital), Core, 10.f * E::DarkScale(Hospital), E::LitScale(Hospital));
	const auto Stops = [Core](float Metres, float EV) { return E::StopsAboveGrey(E::WallLuminance(Core * E::NearWallDim(Metres * 100.f, 350.f), Metres, 0.3f), EV); };
	for (const float Metres : { 0.5f, 1.f, 1.5f, 2.f, 3.f, 4.f, 8.f }) { std::printf("  %.1f m: %.2f..%.2f stops above grey\n", Metres, Stops(Metres, 5.2f), Stops(Metres, 4.7f)); }
	for (float EV = 4.7f; EV <= 5.21f; EV += 0.1f)
	{
		CHECK(Stops(4.f, EV) > 2.f && Stops(4.f, EV) < 3.f);
		CHECK(Stops(1.5f, EV) > Stops(4.f, EV) && Stops(1.5f, EV) < 3.75f);
		CHECK(Stops(0.5f, EV) < 4.5f);
	}
}

int main()
{
	Stamina(); Battery(); BeamColour(); HeadBob(); Stairs(); LookBack(); Health(); Wading(); Limbs(); Exposure();
	std::printf("player logic: %d checks, %d failures\n", Checks, Failures);
	return Failures ? 1 : 0;
}

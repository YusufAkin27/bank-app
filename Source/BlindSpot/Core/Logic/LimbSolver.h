// Engine-independent two-bone limb solver and foot path for the procedural player body.
#pragma once

#include <algorithm>
#include <cmath>

namespace BSLogic
{
struct Vec3
{
	double X = 0.0, Y = 0.0, Z = 0.0;
	Vec3 operator+(const Vec3& O) const { return { X + O.X, Y + O.Y, Z + O.Z }; }
	Vec3 operator-(const Vec3& O) const { return { X - O.X, Y - O.Y, Z - O.Z }; }
	Vec3 operator*(double S) const { return { X * S, Y * S, Z * S }; }
	double Dot(const Vec3& O) const { return X * O.X + Y * O.Y + Z * O.Z; }
	double Length() const { return std::sqrt(Dot(*this)); }
};

struct LimbSolution
{
	Vec3 Joint;   // knee / elbow
	Vec3 End;     // reachable end position
};

struct FootOffset
{
	float Along = 0.f;   // along the movement direction, in half strides (-1..1)
	float Lift = 0.f;    // 0..1
};

struct LimbSolver
{
	/** Pole = direction the joint should point to; it need not be perpendicular to the limb. */
	static LimbSolution Solve(const Vec3& Root, const Vec3& Target, double Upper, double Lower, const Vec3& Pole)
	{
		const Vec3 To = Target - Root;
		const double Wanted = To.Length();
		const Vec3 Dir = Wanted > 1e-6 ? To * (1.0 / Wanted) : Vec3{ 0.0, 0.0, -1.0 };
		// Never fully straight: a locked knee pops when the target crosses the reach limit.
		const double Reach = std::clamp(Wanted, std::fabs(Upper - Lower) + 0.01, (Upper + Lower) * 0.998);

		Vec3 Side = Pole - Dir * Pole.Dot(Dir);
		double SideLength = Side.Length();
		if (SideLength < 1e-6)
		{
			const Vec3 Fallback = std::fabs(Dir.Y) < 0.9 ? Vec3{ 0.0, 1.0, 0.0 } : Vec3{ 1.0, 0.0, 0.0 };
			Side = Fallback - Dir * Fallback.Dot(Dir);
			SideLength = Side.Length();
		}
		Side = Side * (1.0 / SideLength);

		const double AlongDir = (Upper * Upper - Lower * Lower + Reach * Reach) / (2.0 * Reach);
		const double Height = std::sqrt(std::max(0.0, Upper * Upper - AlongDir * AlongDir));
		return { Root + Dir * AlongDir + Side * Height, Root + Dir * Reach };
	}

	/** Cycle 0 = this foot touches down in front, 0.5 = the other one does. Stance slides back at constant speed. */
	static FootOffset FootPath(float Cycle, float RunAlpha)
	{
		const float C = Cycle - std::floor(Cycle);
		const float Stance = 0.62f - 0.24f * std::clamp(RunAlpha, 0.f, 1.f);
		if (C < Stance) { return { 1.f - 2.f * C / Stance, 0.f }; }
		const float T = (C - Stance) / (1.f - Stance);
		const float Ease = T * T * (3.f - 2.f * T);
		return { -1.f + 2.f * Ease, std::sin(3.14159265f * T) };
	}

	/** Ground distance from the body centre to a planted foot at touch-down, so that the stance foot does not slide. */
	static float HalfStride(float StepLength, float RunAlpha)
	{
		return StepLength * (0.62f - 0.24f * std::clamp(RunAlpha, 0.f, 1.f));
	}
};
}

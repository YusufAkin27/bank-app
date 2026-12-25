// One degree of freedom body with damping, end stop and latch. Used by hinged doors (degrees) and drawers (cm).
// Pure C++: no engine types, compiled by Tools/Tests.
#pragma once

#include <algorithm>
#include <cmath>

namespace BSLogic
{
	struct FDoorParams
	{
		float MaxTravel = 100.f;
		/** Exponential speed loss per second. */
		float Damping = 3.2f;
		float MaxSpeed = 520.f;
		float DriveAcceleration = 900.f;
		/** Closing below this travel snaps shut. */
		float LatchTravel = 1.5f;
		float StopRestitution = 0.18f;
		float SettleSpeed = 1.5f;
	};

	struct FDoorStep
	{
		bool bMoved = false;
		bool bLatched = false;
		bool bUnlatched = false;
		bool bHitStop = false;
		bool bArrived = false;
		/** Speed at the moment of latching or of hitting the end stop. */
		float ImpactSpeed = 0.f;
	};

	class FDoorModel
	{
	public:
		void Configure(const FDoorParams& InParams)
		{
			Params = InParams;
			Params.MaxTravel = std::max(0.f, Params.MaxTravel);
			Travel = std::clamp(Travel, 0.f, Params.MaxTravel);
			Previous = Travel;
		}

		void Place(float InTravel)
		{
			Travel = std::clamp(InTravel, 0.f, Params.MaxTravel);
			Previous = Travel;
			Speed = 0.f;
			bDriven = false;
		}

		/** Hand input or shove. Takes over from any automatic movement. */
		void Push(float DeltaSpeed)
		{
			bDriven = false;
			Speed = std::clamp(Speed + DeltaSpeed, -Params.MaxSpeed, Params.MaxSpeed);
		}

		void DriveTo(float InTarget, float InSpeed)
		{
			Target = std::clamp(InTarget, 0.f, Params.MaxTravel);
			DriveSpeed = std::clamp(std::fabs(InSpeed), 1.f, Params.MaxSpeed);
			bDriven = std::fabs(Target - Travel) > 0.01f;
		}

		void CancelDrive() { bDriven = false; }

		FDoorStep Step(float DeltaSeconds)
		{
			FDoorStep Result;
			Previous = Travel;
			float Left = std::clamp(DeltaSeconds, 0.f, 0.25f);
			while (Left > 0.f && IsAwake())
			{
				const float Dt = std::min(Left, 1.f / 240.f);
				Left -= Dt;
				SubStep(Dt, Result);
			}
			Result.bMoved = std::fabs(Travel - Previous) > 0.0001f;
			return Result;
		}

		/** Undo the last Step because something is in the way. SpeedRetention 0 stops the leaf. */
		void Reject(float SpeedRetention)
		{
			Travel = Previous;
			Speed *= std::clamp(SpeedRetention, -1.f, 1.f);
			if (std::fabs(Speed) < Params.SettleSpeed) { Speed = 0.f; }
		}

		/** Friction from an object pushed along with the leaf. */
		void ScaleSpeed(float Factor) { Speed *= std::clamp(Factor, 0.f, 1.f); }

		bool IsAwake() const { return bDriven || Speed != 0.f; }
		bool IsDriven() const { return bDriven; }
		bool IsLatched() const { return Travel <= 0.f; }
		float GetTravel() const { return Travel; }
		float GetPreviousTravel() const { return Previous; }
		float GetSpeed() const { return Speed; }
		float GetTravel01() const { return Params.MaxTravel > 0.f ? Travel / Params.MaxTravel : 0.f; }
		const FDoorParams& GetParams() const { return Params; }

	private:
		void SubStep(float Dt, FDoorStep& Result)
		{
			const bool bWasLatched = IsLatched();
			if (bDriven)
			{
				const float Offset = Target - Travel;
				const float Brake = std::sqrt(2.f * Params.DriveAcceleration * std::fabs(Offset));
				// End stops absorb the leaf, so only targets in between need braking.
				const bool bAtStop = Target <= 0.f || Target >= Params.MaxTravel;
				const float Desired = std::copysign(bAtStop ? DriveSpeed : std::min(DriveSpeed, Brake), Offset);
				const float MaxChange = Params.DriveAcceleration * 1.5f * Dt;
				Speed += std::clamp(Desired - Speed, -MaxChange, MaxChange);
				const float Next = Travel + Speed * Dt;
				const bool bReached = (Offset >= 0.f && Next >= Target) || (Offset <= 0.f && Next <= Target);
				if (bReached && !bAtStop)
				{
					Travel = Target;
					Speed = 0.f;
					bDriven = false;
					Result.bArrived = true;
					if (bWasLatched) { Result.bUnlatched = true; }
					return;
				}
			}
			else
			{
				Speed *= std::exp(-Params.Damping * Dt);
				if (std::fabs(Speed) < Params.SettleSpeed) { Speed = 0.f; }
			}

			Travel += Speed * Dt;

			const bool bClosing = Speed < 0.f || (Speed == 0.f && !bDriven);
			if (!bWasLatched && (Travel <= 0.f || (bClosing && Travel <= Params.LatchTravel)))
			{
				Result.bLatched = true;
				Result.ImpactSpeed = std::fabs(Speed);
				if (bDriven) { Result.bArrived = true; }
				Travel = 0.f;
				Speed = 0.f;
				bDriven = false;
			}
			else if (Travel < 0.f)
			{
				Travel = 0.f;
				Speed = 0.f;
				bDriven = false;
			}
			else if (Travel >= Params.MaxTravel)
			{
				Travel = Params.MaxTravel;
				if (Speed > 0.f)
				{
					Result.bHitStop = true;
					Result.ImpactSpeed = std::max(Result.ImpactSpeed, Speed);
					Speed = Speed > 60.f ? -Speed * Params.StopRestitution : 0.f;
				}
				if (bDriven) { bDriven = false; Result.bArrived = true; }
			}
			if (bWasLatched && Travel > 0.f) { Result.bUnlatched = true; }
		}

		FDoorParams Params;
		float Travel = 0.f;
		float Previous = 0.f;
		float Speed = 0.f;
		float Target = 0.f;
		float DriveSpeed = 0.f;
		bool bDriven = false;
	};
}

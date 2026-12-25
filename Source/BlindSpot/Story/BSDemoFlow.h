// Order of the demo, derived from story flags only. Pure C++ (tested without the engine).
// The step is recomputed after every flag change, so loading any checkpoint or doing things early cannot stall the story.
#pragma once

namespace BSLogic
{
	enum class EDemoStep : int
	{
		// L_Forest
		Drive, LeaveCar, GetFlashlight, FollowPath, FindWayIn, EnterSide, TravelToHospital,
		// L_Hospital
		EnterHospital, ExploreLobby, ReachSecurity, CheckCameras, FindFuse, RestorePower, Chase, LeaveRoom, FollowPhoto, Finale, Done
	};

	struct DemoFlags
	{
		bool bCarStopped = false;
		bool bLeftCar = false;
		bool bHasFlashlight = false;
		bool bGateReached = false;
		bool bBoothSearched = false;
		bool bUsedSideEntrance = false;
		bool bEnteredHospital = false;
		bool bRegisterRead = false;
		bool bSecurityReached = false;
		bool bCameraReveal = false;
		bool bHasFuse = false;
		bool bPowerRestored = false;
		bool bChaseSurvived = false;
		bool bCorridorChanged = false;
		bool bPhotoFound = false;
		bool bComplete = false;
	};

	struct DemoFlow
	{
		/** Later facts imply earlier ones: skipping a step is always allowed. */
		static EDemoStep Resolve(const DemoFlags& F, bool bInHospital)
		{
			if (F.bComplete) return EDemoStep::Done;
			if (!bInHospital)
			{
				if (F.bUsedSideEntrance) return EDemoStep::TravelToHospital;
				// The flashlight is the one thing the forest cannot be crossed without; everything else may be skipped.
				if (!F.bCarStopped && !F.bLeftCar && !F.bHasFlashlight && !F.bGateReached) return EDemoStep::Drive;
				if (!F.bLeftCar && !F.bHasFlashlight && !F.bGateReached) return EDemoStep::LeaveCar;
				if (!F.bHasFlashlight) return EDemoStep::GetFlashlight;
				if (F.bBoothSearched) return EDemoStep::EnterSide;
				if (F.bGateReached) return EDemoStep::FindWayIn;
				return EDemoStep::FollowPath;
			}
			if (F.bPhotoFound) return EDemoStep::Finale;
			if (F.bCorridorChanged) return EDemoStep::FollowPhoto;
			if (F.bChaseSurvived) return EDemoStep::LeaveRoom;
			if (F.bPowerRestored) return EDemoStep::Chase;
			if (F.bCameraReveal) return F.bHasFuse ? EDemoStep::RestorePower : EDemoStep::FindFuse;
			if (F.bSecurityReached) return EDemoStep::CheckCameras;
			if (F.bRegisterRead) return EDemoStep::ReachSecurity;
			return F.bEnteredHospital ? EDemoStep::ExploreLobby : EDemoStep::EnterHospital;
		}
	};
}

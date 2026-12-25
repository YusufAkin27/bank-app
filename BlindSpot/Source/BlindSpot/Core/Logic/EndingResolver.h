// Which of the four endings the player has earned. Pure C++.
#pragma once

namespace BSLogic
{
	/** Same order as EBSEnding. */
	enum class EEnding : int { None, Oblivion, Truth, Loop, Witness };

	/** Final choice in the last room. */
	enum class EFinalChoice : int { Undecided, Leave, Expose, StayWithElif };

	struct EndingInputs
	{
		bool bReachedFinale = false;
		EFinalChoice Choice = EFinalChoice::Undecided;
		int KeyDocumentsRead = 0;
		int KeyDocumentsTotal = 0;
		bool bFoundElifFile = false;
		/** Listened to all tapes in the right order. */
		bool bTapesSolved = false;
		/** Stood still and let the Witness come close without running (secret). */
		bool bFacedWitness = false;
		/** The evacuation list was corrected with the missing names (secret). */
		bool bRestoredNames = false;
		float RealityStability = 100.f;
		int Deaths = 0;
	};

	struct EndingResolver
	{
		/** Share of key documents needed to prove what happened. */
		static constexpr float TruthShare = 0.7f;
		static constexpr float LoopReality = 20.f;

		static bool HasProof(const EndingInputs& In)
		{
			return In.bFoundElifFile && In.KeyDocumentsTotal > 0
				&& static_cast<float>(In.KeyDocumentsRead) >= TruthShare * static_cast<float>(In.KeyDocumentsTotal);
		}

		static EEnding Resolve(const EndingInputs& In)
		{
			if (!In.bReachedFinale || In.Choice == EFinalChoice::Undecided) return EEnding::None;

			// Hidden ending: everything known, the Witness accepted, the names given back. Independent of the last choice
			// except simply walking out.
			const bool bAllDocuments = In.KeyDocumentsTotal > 0 && In.KeyDocumentsRead >= In.KeyDocumentsTotal;
			if (bAllDocuments && In.bFoundElifFile && In.bTapesSolved && In.bFacedWitness && In.bRestoredNames
				&& In.Choice != EFinalChoice::Leave)
			{
				return EEnding::Witness;
			}
			// Staying, or leaving with a mind that no longer holds, starts the night again.
			if (In.Choice == EFinalChoice::StayWithElif || In.RealityStability <= LoopReality) return EEnding::Loop;
			if (In.Choice == EFinalChoice::Expose && HasProof(In)) return EEnding::Truth;
			// Leaving, or accusing without proof: nobody remembers.
			return EEnding::Oblivion;
		}
	};
}

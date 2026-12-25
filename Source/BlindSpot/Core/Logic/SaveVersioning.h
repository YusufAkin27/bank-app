// Pure save-file rules: container format, corruption check, version path, slot and spawn decisions.
#pragma once

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace BSLogic
{
	/** Raise when UBSSaveGame changes meaning, and add the matching step to UBSSaveSubsystem::Migrate. */
	inline constexpr std::uint32_t CurrentSaveVersion = 1;
	inline constexpr std::uint32_t OldestSupportedSaveVersion = 1;
	inline constexpr std::uint32_t SaveMagic = 0x4E4B5342u; // "BSKN"
	inline constexpr std::size_t SaveHeaderSize = 16;

	enum class SaveVerdict : std::uint8_t { Ok, Missing, BadMagic, Truncated, Corrupt, TooOld, TooNew };

	inline std::uint32_t Crc32(const std::uint8_t* Data, std::size_t Size)
	{
		std::uint32_t Crc = 0xFFFFFFFFu;
		for (std::size_t I = 0; I < Size; ++I)
		{
			Crc ^= Data[I];
			for (int Bit = 0; Bit < 8; ++Bit) { Crc = (Crc >> 1) ^ (0xEDB88320u & (0u - (Crc & 1u))); }
		}
		return ~Crc;
	}

	inline void WriteU32(std::uint8_t* Out, std::uint32_t V)
	{
		for (int I = 0; I < 4; ++I) { Out[I] = static_cast<std::uint8_t>(V >> (8 * I)); }
	}

	inline std::uint32_t ReadU32(const std::uint8_t* In)
	{
		std::uint32_t V = 0;
		for (int I = 0; I < 4; ++I) { V |= static_cast<std::uint32_t>(In[I]) << (8 * I); }
		return V;
	}

	/** Layout: magic, version, payload size, payload CRC32; little endian. */
	inline std::array<std::uint8_t, SaveHeaderSize> MakeSaveHeader(const std::uint8_t* Payload, std::size_t Size, std::uint32_t Version = CurrentSaveVersion)
	{
		std::array<std::uint8_t, SaveHeaderSize> Header{};
		WriteU32(&Header[0], SaveMagic);
		WriteU32(&Header[4], Version);
		WriteU32(&Header[8], static_cast<std::uint32_t>(Size));
		WriteU32(&Header[12], Crc32(Payload, Size));
		return Header;
	}

	inline SaveVerdict InspectSave(const std::uint8_t* File, std::size_t Size)
	{
		if (!File || Size == 0) { return SaveVerdict::Missing; }
		if (Size < SaveHeaderSize) { return SaveVerdict::Truncated; }
		if (ReadU32(File) != SaveMagic) { return SaveVerdict::BadMagic; }
		if (Size - SaveHeaderSize < ReadU32(File + 8)) { return SaveVerdict::Truncated; }
		if (Size - SaveHeaderSize != ReadU32(File + 8)) { return SaveVerdict::Corrupt; }
		if (Crc32(File + SaveHeaderSize, Size - SaveHeaderSize) != ReadU32(File + 12)) { return SaveVerdict::Corrupt; }
		const std::uint32_t Version = ReadU32(File + 4);
		if (Version > CurrentSaveVersion) { return SaveVerdict::TooNew; }
		if (Version < OldestSupportedSaveVersion) { return SaveVerdict::TooOld; }
		return SaveVerdict::Ok;
	}

	enum class SaveSource : std::uint8_t { None, Main, Backup };

	inline SaveSource ChooseSource(SaveVerdict Main, SaveVerdict Backup)
	{
		if (Main == SaveVerdict::Ok) { return SaveSource::Main; }
		return Backup == SaveVerdict::Ok ? SaveSource::Backup : SaveSource::None;
	}

	/** Only a readable main file may replace the backup; otherwise a bad write would destroy the last good copy. */
	inline bool ShouldRotateBackup(SaveVerdict Main) { return Main == SaveVerdict::Ok; }

	/** Versions whose upgrade step must run, in order: From, From+1, ... To-1. */
	inline std::vector<std::uint32_t> MigrationPath(std::uint32_t From, std::uint32_t To)
	{
		std::vector<std::uint32_t> Path;
		for (std::uint32_t V = From; V < To; ++V) { Path.push_back(V); }
		return Path;
	}

	struct SlotStamp
	{
		int Slot = -1;
		std::int64_t Ticks = 0;
	};

	inline int LatestSlot(const std::vector<SlotStamp>& Slots)
	{
		const auto It = std::max_element(Slots.begin(), Slots.end(), [](const SlotStamp& A, const SlotStamp& B) { return A.Ticks < B.Ticks; });
		return It == Slots.end() ? -1 : It->Slot;
	}

	struct ManualSaveFacts
	{
		bool bInSafeZone = false;
		bool bBeingHunted = false;
		bool bHidden = false;
		bool bDead = false;
		bool bInputLocked = false;
	};

	inline bool CanManualSave(const ManualSaveFacts& F)
	{
		return F.bInSafeZone && !F.bBeingHunted && !F.bHidden && !F.bDead && !F.bInputLocked;
	}

	struct SpawnFacts
	{
		bool bSavedSpotFree = true;
		bool bHasCheckpointStart = false;
		bool bCreaturePresent = false;
		float CreatureDistanceCm = 0.f;
	};

	struct SpawnPlan
	{
		bool bUseCheckpointStart = false;
		bool bDismissCreature = false;
		float GraceSeconds = 0.f;
	};

	inline constexpr float SafeCreatureDistanceCm = 2500.f;

	/** The saved spot wins; a blocked one falls back to the checkpoint. A near creature is always sent away. */
	inline SpawnPlan PlanSpawn(const SpawnFacts& F)
	{
		SpawnPlan Plan;
		Plan.bUseCheckpointStart = !F.bSavedSpotFree && F.bHasCheckpointStart;
		Plan.bDismissCreature = F.bCreaturePresent && F.CreatureDistanceCm < SafeCreatureDistanceCm;
		Plan.GraceSeconds = Plan.bDismissCreature ? 12.f : 8.f;
		return Plan;
	}
}

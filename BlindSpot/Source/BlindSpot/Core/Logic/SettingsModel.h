// Pure settings rules: presets, clamps, upscaler choice, Turkish casing. Standard library only.
#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <string>
#include <string_view>

namespace BSLogic
{
	enum class QualityPreset : std::uint8_t { Low, Medium, High, Ultra, Cinematic, Custom };

	/** Every group uses the engine's scalability scale: 0 low .. 4 cinematic. */
	struct GraphicsLevels
	{
		int ViewDistance = 2;
		int Textures = 2;
		int Shadows = 2;
		int Reflections = 2;
		int GlobalIllumination = 2;
		int Effects = 2;
		int Foliage = 2;
		int AntiAliasing = 2;
		int Fog = 2;
		bool bLumen = true;
		bool bRayTracing = false;
		int RenderScale = 100;

		bool operator==(const GraphicsLevels&) const = default;
	};

	inline GraphicsLevels PresetLevels(QualityPreset Preset, bool bRayTracingSupported)
	{
		const auto Uniform = [](int L) { return GraphicsLevels{ L, L, L, L, L, L, L, L, L, true, false, 100 }; };
		GraphicsLevels Out;
		switch (Preset)
		{
		case QualityPreset::Low:       Out = Uniform(0); Out.bLumen = false; Out.RenderScale = 67; break;
		case QualityPreset::Medium:    Out = Uniform(1); Out.RenderScale = 75; break;
		case QualityPreset::High:      Out = Uniform(2); Out.RenderScale = 85; break;
		case QualityPreset::Ultra:     Out = Uniform(3); break;
		case QualityPreset::Cinematic: Out = Uniform(4); Out.bRayTracing = bRayTracingSupported; break;
		case QualityPreset::Custom:    Out = Uniform(2); break;
		}
		return Out;
	}

	inline QualityPreset DetectPreset(const GraphicsLevels& Levels, bool bRayTracingSupported)
	{
		for (int I = 0; I < static_cast<int>(QualityPreset::Custom); ++I)
		{
			const auto Preset = static_cast<QualityPreset>(I);
			if (PresetLevels(Preset, bRayTracingSupported) == Levels) { return Preset; }
		}
		return QualityPreset::Custom;
	}

	inline float ClampSetting(float Value, float Min, float Max, float Fallback)
	{
		return std::isfinite(Value) ? std::clamp(Value, Min, Max) : Fallback;
	}

	/** Snaps to the step grid, so repeated left/right presses never drift. */
	inline float StepSetting(float Value, int Direction, float Min, float Max, float Step)
	{
		const float Index = std::round((Value - Min) / Step) + static_cast<float>(Direction);
		return std::clamp(Min + Index * Step, Min, Max);
	}

	inline int CycleIndex(int Current, int Direction, int Count)
	{
		return Count <= 0 ? 0 : ((Current + Direction) % Count + Count) % Count;
	}

	enum class Upscaler : std::uint8_t { None, TSR, DLSS, FSR, XeSS };

	struct UpscalerSupport
	{
		bool bDLSS = false;
		bool bFSR = false;
		bool bXeSS = false;
	};

	inline bool IsUpscalerAvailable(Upscaler Kind, const UpscalerSupport& Support)
	{
		switch (Kind)
		{
		case Upscaler::DLSS: return Support.bDLSS;
		case Upscaler::FSR:  return Support.bFSR;
		case Upscaler::XeSS: return Support.bXeSS;
		default:             return true;
		}
	}

	/** A saved choice whose plugin is gone falls back to the engine's own upscaler. */
	inline Upscaler ResolveUpscaler(Upscaler Requested, const UpscalerSupport& Support)
	{
		return IsUpscalerAvailable(Requested, Support) ? Requested : Upscaler::TSR;
	}

	inline Upscaler NextUpscaler(Upscaler Current, int Direction, const UpscalerSupport& Support)
	{
		constexpr int Count = 5;
		int Index = static_cast<int>(Current);
		for (int I = 0; I < Count; ++I)
		{
			Index = CycleIndex(Index, Direction >= 0 ? 1 : -1, Count);
			if (IsUpscalerAvailable(static_cast<Upscaler>(Index), Support)) { return static_cast<Upscaler>(Index); }
		}
		return Upscaler::None;
	}

	/** Perceptual slider to linear gain. */
	inline float VolumeToGain(float Slider01)
	{
		const float V = ClampSetting(Slider01, 0.f, 1.f, 1.f);
		return V * V;
	}

	// ---- Turkish-aware casing ---------------------------------------------------------------------------------

	inline char32_t ToUpperChar(char32_t C, bool bTurkish)
	{
		if (bTurkish && C == U'i') { return U'\u0130'; }
		if (C == U'\u0131') { return U'I'; }
		if (C >= U'a' && C <= U'z') { return C - 32; }
		if (C >= 0x00E0 && C <= 0x00FE && C != 0x00F7) { return C - 32; }          // Latin-1: ç ö ü â î û
		if (C == U'\u011F') { return U'\u011E'; }                                  // ğ
		if (C == U'\u015F') { return U'\u015E'; }                                  // ş
		return C;
	}

	inline char32_t ToLowerChar(char32_t C, bool bTurkish)
	{
		if (C == U'\u0130') { return U'i'; }
		if (bTurkish && C == U'I') { return U'\u0131'; }
		if (C >= U'A' && C <= U'Z') { return C + 32; }
		if (C >= 0x00C0 && C <= 0x00DE && C != 0x00D7) { return C + 32; }
		if (C == U'\u011E') { return U'\u011F'; }
		if (C == U'\u015E') { return U'\u015F'; }
		return C;
	}

	inline std::u32string ToUpper(std::u32string_view In, bool bTurkish)
	{
		std::u32string Out(In);
		for (char32_t& C : Out) { C = ToUpperChar(C, bTurkish); }
		return Out;
	}

	inline std::u32string ToLower(std::u32string_view In, bool bTurkish)
	{
		std::u32string Out(In);
		for (char32_t& C : Out) { C = ToLowerChar(C, bTurkish); }
		return Out;
	}
}

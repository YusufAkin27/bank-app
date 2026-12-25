// Pure puzzle rules. Every model: no dead ends, Serialize()/Restore() round-trips, bad save text leaves a valid state.
#pragma once

#include "Core/Logic/SettingsModel.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace BSLogic
{
	namespace Detail
	{
		inline std::string JoinInts(const std::vector<int>& Values)
		{
			std::string Out;
			for (std::size_t I = 0; I < Values.size(); ++I) { if (I) { Out += ','; } Out += std::to_string(Values[I]); }
			return Out;
		}

		/** Empty result when the text is not exactly Count integers. */
		inline std::vector<int> SplitInts(std::string_view Text, std::size_t Count)
		{
			std::vector<int> Out;
			const std::string Copy(Text);
			const char* P = Copy.c_str();
			while (*P)
			{
				char* End = nullptr;
				const long V = std::strtol(P, &End, 10);
				if (End == P) { return {}; }
				Out.push_back(static_cast<int>(V));
				P = End;
				if (*P == ',') { ++P; }
				else if (*P) { return {}; }
			}
			return Out.size() == Count ? Out : std::vector<int>{};
		}

		inline bool IsPermutation(const std::vector<int>& Values)
		{
			std::vector<bool> Seen(Values.size(), false);
			for (int V : Values)
			{
				if (V < 0 || V >= static_cast<int>(Values.size()) || Seen[static_cast<std::size_t>(V)]) { return false; }
				Seen[static_cast<std::size_t>(V)] = true;
			}
			return true;
		}
	}

	// ---- Fuse panel -------------------------------------------------------------------------------------------

	/** Slots hold an ampere rating, 0 = empty. A wrong fuse trips the main switch and is never consumed. */
	class FusePanelModel
	{
	public:
		enum class Result : std::uint8_t { Incomplete, Tripped, Energised };

		FusePanelModel() = default;
		explicit FusePanelModel(std::vector<int> InRequired) : Required(std::move(InRequired)), Slots(Required.size(), 0) {}

		int Num() const { return static_cast<int>(Slots.size()); }
		int At(int Slot) const { return Valid(Slot) ? Slots[static_cast<std::size_t>(Slot)] : 0; }
		int RequiredAt(int Slot) const { return Valid(Slot) ? Required[static_cast<std::size_t>(Slot)] : 0; }
		bool IsEnergised() const { return bMainOn; }

		/** Puts Rating in the slot and returns what was there before. The main switch must be off. */
		int Exchange(int Slot, int Rating)
		{
			if (!Valid(Slot) || bMainOn) { return Rating; }
			return std::exchange(Slots[static_cast<std::size_t>(Slot)], std::max(0, Rating));
		}

		Result ThrowMain()
		{
			if (std::find(Slots.begin(), Slots.end(), 0) != Slots.end()) { return Result::Incomplete; }
			bMainOn = Slots == Required;
			return bMainOn ? Result::Energised : Result::Tripped;
		}

		void SwitchOff() { bMainOn = false; }

		/** What an empty slot takes next while the player presses it repeatedly: each held rating once, then empty. */
		static int NextRating(int Current, std::vector<int> Held)
		{
			std::sort(Held.begin(), Held.end());
			for (int R : Held) { if (R > Current) { return R; } }
			return 0;
		}

		/** Fuses of one rating that must still be found, given what is held. */
		int Missing(int Rating, int Held) const
		{
			int Need = 0, Placed = 0;
			for (std::size_t I = 0; I < Slots.size(); ++I) { Need += Required[I] == Rating; Placed += Slots[I] == Rating; }
			return std::max(0, Need - Placed - Held);
		}

		std::string Serialize() const { std::vector<int> V = Slots; V.push_back(bMainOn); return Detail::JoinInts(V); }
		void Restore(std::string_view Text)
		{
			std::vector<int> V = Detail::SplitInts(Text, Slots.size() + 1);
			if (V.empty()) { return; }
			const bool bOn = V.back() != 0;
			V.pop_back();
			for (int& R : V) { R = std::max(0, R); }
			Slots = std::move(V);
			bMainOn = bOn && Slots == Required;
		}

	private:
		bool Valid(int Slot) const { return Slot >= 0 && Slot < Num(); }
		std::vector<int> Required;
		std::vector<int> Slots;
		bool bMainOn = false;
	};

	// ---- Generator --------------------------------------------------------------------------------------------

	/** Old diesel: fuel valve, choke, three primer strokes, ignition, crank. Too much priming floods it; closing the choke and cranking clears it. */
	class GeneratorModel
	{
	public:
		enum class Result : std::uint8_t { Running, NoFuel, NotPrimed, NoIgnition, Cold, Flooded, Cleared };
		static constexpr int NeededStrokes = 3;
		static constexpr int FloodStrokes = 6;

		bool bFuel = false, bChoke = false, bIgnition = false, bRunning = false;
		int Strokes = 0;

		void ToggleFuel() { if (!bRunning) { bFuel = !bFuel; } }
		void ToggleChoke() { if (!bRunning) { bChoke = !bChoke; } }
		void ToggleIgnition() { bIgnition = !bIgnition; if (!bIgnition) { bRunning = false; } }
		void Prime() { if (!bRunning && bFuel) { Strokes = std::min(Strokes + 1, FloodStrokes); } }
		bool IsFlooded() const { return Strokes >= FloodStrokes; }

		Result Crank()
		{
			if (bRunning) { return Result::Running; }
			if (IsFlooded())
			{
				if (bChoke) { return Result::Flooded; }
				Strokes = 0;
				return Result::Cleared;
			}
			if (!bFuel) { return Result::NoFuel; }
			if (Strokes < NeededStrokes) { return Result::NotPrimed; }
			if (!bIgnition) { return Result::NoIgnition; }
			if (!bChoke) { return Result::Cold; }
			bRunning = true;
			Strokes = 0;
			return Result::Running;
		}

		std::string Serialize() const { return Detail::JoinInts({ bFuel, bChoke, bIgnition, bRunning, Strokes }); }
		void Restore(std::string_view Text)
		{
			const std::vector<int> V = Detail::SplitInts(Text, 5);
			if (V.empty()) { return; }
			bFuel = V[0] != 0; bChoke = V[1] != 0; bIgnition = V[2] != 0; bRunning = V[3] != 0 && bIgnition;
			Strokes = std::clamp(V[4], 0, FloodStrokes);
		}
	};

	// ---- Keypad -----------------------------------------------------------------------------------------------

	class KeypadModel
	{
	public:
		enum class Result : std::uint8_t { Typing, Accepted, Rejected };

		KeypadModel() = default;
		explicit KeypadModel(std::string InCode) : Code(std::move(InCode)) {}

		Result Press(char Digit)
		{
			if (bSolved || Code.empty()) { return bSolved ? Result::Accepted : Result::Typing; }
			Entry += Digit;
			if (Entry.size() < Code.size()) { return Result::Typing; }
			bSolved = Entry == Code;
			if (!bSolved) { Entry.clear(); ++Failures; }
			return bSolved ? Result::Accepted : Result::Rejected;
		}

		void Clear() { if (!bSolved) { Entry.clear(); } }
		bool IsSolved() const { return bSolved; }
		int GetFailures() const { return Failures; }
		std::size_t Length() const { return Code.size(); }
		const std::string& GetEntry() const { return Entry; }

		/** Every third failure pauses the panel for a moment; it never locks for good. */
		float LockSeconds() const { return Failures > 0 && Failures % 3 == 0 ? 5.f : 0.f; }

		std::string Serialize() const { return Detail::JoinInts({ bSolved, Failures }); }
		void Restore(std::string_view Text)
		{
			const std::vector<int> V = Detail::SplitInts(Text, 2);
			if (V.empty()) { return; }
			bSolved = V[0] != 0; Failures = std::max(0, V[1]); Entry = bSolved ? Code : std::string();
		}

	private:
		std::string Code, Entry;
		int Failures = 0;
		bool bSolved = false;
	};

	// ---- Radio tuning -----------------------------------------------------------------------------------------

	class RadioModel
	{
	public:
		float Min = 520.f, Max = 1610.f, Target = 1071.f, Tolerance = 4.f, HoldSeconds = 3.f;
		float Frequency = 640.f, Held = 0.f;
		bool bSolved = false;

		void Tune(float Delta) { if (!bSolved) { Frequency = std::clamp(Frequency + Delta, Min, Max); } }

		/** 1 on the station, fades to 0 about ten tolerances away. Drives volume and static. */
		float Signal() const
		{
			const float D = std::fabs(Frequency - SafeTarget()) / (std::max(Tolerance, 0.5f) * 4.f);
			return std::exp(-D * D);
		}

		bool OnStation() const { return std::fabs(Frequency - SafeTarget()) <= std::max(Tolerance, 0.5f); }

		bool Advance(float DeltaSeconds)
		{
			if (bSolved) { return true; }
			Held = OnStation() ? Held + DeltaSeconds : 0.f;
			bSolved = Held >= HoldSeconds;
			return bSolved;
		}

		std::string Serialize() const { return Detail::JoinInts({ static_cast<int>(std::lround(Frequency * 10.f)), bSolved }); }
		void Restore(std::string_view Text)
		{
			const std::vector<int> V = Detail::SplitInts(Text, 2);
			if (V.empty()) { return; }
			Frequency = std::clamp(static_cast<float>(V[0]) / 10.f, Min, Max); bSolved = V[1] != 0; Held = 0.f;
		}

	private:
		/** A target authored outside the dial would be unreachable. */
		float SafeTarget() const { return std::clamp(Target, Min, Max); }
	};

	// ---- Ordering (tapes, photo pieces) -----------------------------------------------------------------------

	/** Pieces on places; piece I belongs on place I. Pieces may also need turning (Turns > 1). */
	class ArrangementModel
	{
	public:
		ArrangementModel() = default;

		/** The seed only shuffles; swapping and turning reach every arrangement, so each start can be solved. */
		ArrangementModel(int Count, int InTurns, std::uint32_t Seed) : Turns(std::max(1, InTurns))
		{
			Count = std::max(2, Count);
			for (int I = 0; I < Count; ++I) { Places.push_back(I); Rotations.push_back(0); }
			std::uint32_t State = Seed * 2654435761u + 12345u;
			const auto Next = [&State](int Bound) { State = State * 1664525u + 1013904223u; return static_cast<int>((State >> 16) % static_cast<std::uint32_t>(Bound)); };
			for (int I = Count - 1; I > 0; --I) { std::swap(Places[static_cast<std::size_t>(I)], Places[static_cast<std::size_t>(Next(I + 1))]); }
			for (int& R : Rotations) { R = Next(Turns); }
			if (IsSolved()) { std::swap(Places[0], Places[1]); }
		}

		int Num() const { return static_cast<int>(Places.size()); }
		int PieceAt(int Place) const { return Valid(Place) ? Places[static_cast<std::size_t>(Place)] : -1; }
		int RotationOf(int Piece) const { return Valid(Piece) ? Rotations[static_cast<std::size_t>(Piece)] : 0; }
		int GetSelected() const { return Selected; }

		/** First press picks a place, the second swaps with it; pressing the same place puts it back. */
		void Press(int Place)
		{
			if (!Valid(Place) || IsSolved()) { return; }
			if (Selected < 0) { Selected = Place; return; }
			if (Selected != Place) { std::swap(Places[static_cast<std::size_t>(Selected)], Places[static_cast<std::size_t>(Place)]); }
			Selected = -1;
		}

		void Turn(int Place)
		{
			if (!Valid(Place) || IsSolved()) { return; }
			int& R = Rotations[static_cast<std::size_t>(PieceAt(Place))];
			R = (R + 1) % Turns;
		}

		int CorrectCount() const
		{
			int N = 0;
			for (int I = 0; I < Num(); ++I) { N += PieceAt(I) == I && RotationOf(I) == 0; }
			return N;
		}

		bool IsSolved() const { return Num() > 0 && CorrectCount() == Num(); }

		std::string Serialize() const { std::vector<int> V = Places; V.insert(V.end(), Rotations.begin(), Rotations.end()); return Detail::JoinInts(V); }
		void Restore(std::string_view Text)
		{
			const std::vector<int> V = Detail::SplitInts(Text, Places.size() * 2);
			if (V.empty()) { return; }
			const auto Mid = V.begin() + static_cast<std::ptrdiff_t>(Places.size());
			const std::vector<int> P(V.begin(), Mid);
			if (!Detail::IsPermutation(P)) { return; }
			Places = P;
			Rotations.assign(Mid, V.end());
			for (int& R : Rotations) { R = CycleIndex(R, 0, Turns); }
			Selected = -1;
		}

	private:
		bool Valid(int I) const { return I >= 0 && I < Num(); }
		std::vector<int> Places, Rotations;
		int Turns = 1;
		int Selected = -1;
	};

	// ---- Word entry (computer terminal, mirror text) ----------------------------------------------------------

	inline constexpr std::u32string_view WheelAlphabet = U"ABC\u00C7DEFG\u011EHI\u0130JKLMNO\u00D6PRS\u015ETU\u00DCVYZ0123456789 ";

	/** Letter wheels, one per character: usable with a gamepad and never asks for a keyboard layout. */
	class WordEntryModel
	{
	public:
		WordEntryModel() = default;
		explicit WordEntryModel(std::u32string_view InAnswer)
		{
			for (char32_t C : ToUpper(InAnswer, true)) { if (WheelAlphabet.find(C) != std::u32string_view::npos) { Answer += C; } }
			Wheels.assign(Answer.size(), 0);
		}

		int Num() const { return static_cast<int>(Wheels.size()); }
		int GetCursor() const { return Cursor; }
		void MoveCursor(int Direction) { if (!bSolved) { Cursor = CycleIndex(Cursor, Direction, Num()); } }
		void Spin(int Direction)
		{
			if (bSolved || Wheels.empty()) { return; }
			int& W = Wheels[static_cast<std::size_t>(Cursor)];
			W = CycleIndex(W, Direction, static_cast<int>(WheelAlphabet.size()));
		}

		std::u32string Word() const
		{
			std::u32string Out;
			for (int W : Wheels) { Out += WheelAlphabet[static_cast<std::size_t>(W)]; }
			return Out;
		}

		bool Submit()
		{
			if (!bSolved && Num() > 0) { bSolved = Word() == Answer; if (!bSolved) { ++Failures; } }
			return bSolved;
		}

		bool IsSolved() const { return bSolved; }
		int GetFailures() const { return Failures; }
		const std::u32string& GetAnswer() const { return Answer; }

		std::string Serialize() const { std::vector<int> V = Wheels; V.push_back(Failures); V.push_back(bSolved); return Detail::JoinInts(V); }
		void Restore(std::string_view Text)
		{
			const std::vector<int> V = Detail::SplitInts(Text, Wheels.size() + 2);
			if (V.empty()) { return; }
			for (std::size_t I = 0; I < Wheels.size(); ++I) { Wheels[I] = CycleIndex(V[I], 0, static_cast<int>(WheelAlphabet.size())); }
			Failures = std::max(0, V[Wheels.size()]);
			bSolved = V.back() != 0 && Word() == Answer;
		}

	private:
		std::u32string Answer;
		std::vector<int> Wheels;
		int Cursor = 0;
		int Failures = 0;
		bool bSolved = false;
	};

	// ---- Valves -----------------------------------------------------------------------------------------------

	/**
	 * Handwheels that drain a flooded room. Only the next valve of the order moves the water. Any other wheel binds
	 * after an eighth of its travel and back pressure closes it again, so a wrong choice costs time, never progress.
	 */
	class ValveModel
	{
	public:
		static constexpr float BindAt = 0.125f;

		ValveModel() = default;

		/** InOrder[k] = index of the valve opened at step k. Anything but a permutation becomes 0,1,2.. */
		ValveModel(std::vector<int> InOrder, float InTurnsToOpen)
			: Order(std::move(InOrder)), Openings(Order.size(), 0.f), Turns(std::max(0.25f, InTurnsToOpen))
		{
			if (!Detail::IsPermutation(Order)) { for (std::size_t I = 0; I < Order.size(); ++I) { Order[I] = static_cast<int>(I); } }
		}

		int Num() const { return static_cast<int>(Openings.size()); }
		int GetOpenCount() const { return Done; }
		bool IsSolved() const { return Num() > 0 && Done == Num(); }
		float Opening(int Valve) const { return Valid(Valve) ? Openings[static_cast<std::size_t>(Valve)] : 0.f; }
		bool IsOpen(int Valve) const { for (int K = 0; K < Done; ++K) { if (Order[static_cast<std::size_t>(K)] == Valve) { return true; } } return false; }
		bool IsNext(int Valve) const { return Valid(Valve) && !IsSolved() && Order[static_cast<std::size_t>(Done)] == Valve; }
		float WheelTurns(int Valve) const { return Opening(Valve) * Turns; }

		/** Turns the wheel by whole revolutions; returns true when this makes the valve fully open. */
		bool Turn(int Valve, float Revolutions)
		{
			if (!Valid(Valve) || IsOpen(Valve) || IsSolved()) { return false; }
			const bool bNext = IsNext(Valve);
			float& O = Openings[static_cast<std::size_t>(Valve)];
			O = std::clamp(O + Revolutions / Turns, 0.f, bNext ? 1.f : BindAt);
			if (!bNext || O < 0.999f) { return false; }
			O = 1.f;
			++Done;
			return true;
		}

		bool IsBinding(int Valve) const { return Valid(Valve) && !IsNext(Valve) && !IsOpen(Valve) && Opening(Valve) >= BindAt; }

		/** Back pressure on wheels that are not held. Returns true while any wheel still moves. */
		bool Settle(float DeltaSeconds, int HeldValve)
		{
			bool bMoving = false;
			for (int I = 0; I < Num(); ++I)
			{
				float& O = Openings[static_cast<std::size_t>(I)];
				if (I == HeldValve || IsNext(I) || IsOpen(I) || O <= 0.f) { continue; }
				O = std::max(0.f, O - DeltaSeconds * 0.2f);
				bMoving |= O > 0.f;
			}
			return bMoving;
		}

		/** 0 flooded .. 1 drained; follows the open valve continuously. */
		float Drained01() const
		{
			if (Num() == 0) { return 0.f; }
			const float Partial = IsSolved() ? 0.f : Opening(Order[static_cast<std::size_t>(Done)]);
			return (static_cast<float>(Done) + Partial) / static_cast<float>(Num());
		}

		std::string Serialize() const
		{
			const int Partial = IsSolved() || Num() == 0 ? 0 : static_cast<int>(std::lround(Opening(Order[static_cast<std::size_t>(Done)]) * 1000.f));
			return Detail::JoinInts({ Num(), Done, Partial });
		}
		void Restore(std::string_view Text)
		{
			const std::vector<int> V = Detail::SplitInts(Text, 3);
			if (V.empty() || V[0] != Num()) { return; }
			Done = std::clamp(V[1], 0, Num());
			std::fill(Openings.begin(), Openings.end(), 0.f);
			for (int K = 0; K < Done; ++K) { Openings[static_cast<std::size_t>(Order[static_cast<std::size_t>(K)])] = 1.f; }
			if (!IsSolved() && Num() > 0) { Openings[static_cast<std::size_t>(Order[static_cast<std::size_t>(Done)])] = std::clamp(static_cast<float>(V[2]) / 1000.f, 0.f, 0.99f); }
		}

	private:
		bool Valid(int I) const { return I >= 0 && I < Num(); }
		std::vector<int> Order;
		std::vector<float> Openings;
		float Turns = 3.f;
		int Done = 0;
	};

	// ---- Symbol rings -----------------------------------------------------------------------------------------

	class SymbolMatchModel
	{
	public:
		SymbolMatchModel() = default;
		SymbolMatchModel(std::vector<int> InTarget, int InSymbols) : Target(std::move(InTarget)), Symbols(std::max(2, InSymbols)), Rings(Target.size(), 0)
		{
			for (int& T : Target) { T = CycleIndex(T, 0, Symbols); }
			if (IsSolved()) { Rings[0] = 1; }
		}

		int Num() const { return static_cast<int>(Rings.size()); }
		int At(int Ring) const { return Valid(Ring) ? Rings[static_cast<std::size_t>(Ring)] : 0; }
		int TargetAt(int Ring) const { return Valid(Ring) ? Target[static_cast<std::size_t>(Ring)] : 0; }
		void Rotate(int Ring, int Direction) { if (Valid(Ring) && !IsSolved()) { int& R = Rings[static_cast<std::size_t>(Ring)]; R = CycleIndex(R, Direction, Symbols); } }
		bool IsSolved() const { return Num() > 0 && Rings == Target; }

		std::string Serialize() const { return Detail::JoinInts(Rings); }
		void Restore(std::string_view Text)
		{
			std::vector<int> V = Detail::SplitInts(Text, Rings.size());
			if (V.empty()) { return; }
			for (int& R : V) { R = CycleIndex(R, 0, Symbols); }
			Rings = std::move(V);
		}

	private:
		bool Valid(int I) const { return I >= 0 && I < Num(); }
		std::vector<int> Target;
		int Symbols = 6;
		std::vector<int> Rings;
	};

	// ---- Circuit board ----------------------------------------------------------------------------------------

	enum class WireShape : std::uint8_t { None, End, Straight, Corner, Tee, Cross };

	/** Which mesh shows a tile and how many clockwise quarter turns it needs. Meshes are modelled as N, N+S, N+E, N+E+S, all. */
	inline std::pair<WireShape, int> WireShapeOf(int Mask)
	{
		constexpr std::pair<int, WireShape> Shapes[] = { { 1, WireShape::End }, { 5, WireShape::Straight }, { 3, WireShape::Corner }, { 7, WireShape::Tee }, { 15, WireShape::Cross } };
		for (const auto& [Base, Shape] : Shapes)
		{
			int M = Base;
			for (int Turn = 0; Turn < 4; ++Turn, M = ((M << 1) | (M >> 3)) & 15) { if (M == Mask) { return { Shape, Turn }; } }
		}
		return { WireShape::None, 0 };
	}

	/** Rotating wire tiles. A tile is a mask of N=1 E=2 S=4 W=8 in its solved orientation; the start is the solution turned at random. */
	class CircuitModel
	{
	public:
		CircuitModel() = default;
		CircuitModel(int InWidth, std::vector<int> InSolved, int InSource, int InSink, std::uint32_t Seed)
			: Width(std::max(1, InWidth)), Solved(std::move(InSolved)), Turns(Solved.size(), 0), Source(InSource), Sink(InSink)
		{
			std::uint32_t State = Seed * 2654435761u + 99991u;
			for (int& T : Turns) { State = State * 1664525u + 1013904223u; T = static_cast<int>((State >> 16) % 4u); }
			// Breaking the source tile is enough to guarantee an unsolved start.
			for (int I = 0; I < 4 && IsSolved(); ++I) { Rotate(Source); }
		}

		int Num() const { return static_cast<int>(Solved.size()); }
		int GetWidth() const { return Width; }
		int TurnsOf(int Tile) const { return Valid(Tile) ? Turns[static_cast<std::size_t>(Tile)] : 0; }
		int MaskOf(int Tile) const { return Valid(Tile) ? Rotated(Solved[static_cast<std::size_t>(Tile)], TurnsOf(Tile)) : 0; }
		int SolvedMaskOf(int Tile) const { return Valid(Tile) ? Solved[static_cast<std::size_t>(Tile)] : 0; }
		void Rotate(int Tile) { if (Valid(Tile)) { int& T = Turns[static_cast<std::size_t>(Tile)]; T = (T + 1) % 4; } }

		/** Tiles reached by current from the source. */
		std::vector<bool> Powered() const
		{
			std::vector<bool> Seen(Solved.size(), false);
			if (!Valid(Source)) { return Seen; }
			std::vector<int> Open{ Source };
			Seen[static_cast<std::size_t>(Source)] = true;
			while (!Open.empty())
			{
				const int Tile = Open.back();
				Open.pop_back();
				for (int Dir = 0; Dir < 4; ++Dir)
				{
					const int Next = Neighbour(Tile, Dir);
					if (Next < 0 || Seen[static_cast<std::size_t>(Next)]) { continue; }
					if (!(MaskOf(Tile) & (1 << Dir)) || !(MaskOf(Next) & (1 << ((Dir + 2) % 4)))) { continue; }
					Seen[static_cast<std::size_t>(Next)] = true;
					Open.push_back(Next);
				}
			}
			return Seen;
		}

		bool IsSolved() const { return Valid(Sink) && Powered()[static_cast<std::size_t>(Sink)]; }

		std::string Serialize() const { return Detail::JoinInts(Turns); }
		void Restore(std::string_view Text)
		{
			std::vector<int> V = Detail::SplitInts(Text, Turns.size());
			if (V.empty()) { return; }
			for (int& T : V) { T = CycleIndex(T, 0, 4); }
			Turns = std::move(V);
		}

	private:
		bool Valid(int I) const { return I >= 0 && I < Num(); }
		static int Rotated(int Mask, int Count) { for (int I = 0; I < Count; ++I) { Mask = ((Mask << 1) | (Mask >> 3)) & 15; } return Mask; }
		int Neighbour(int Tile, int Dir) const
		{
			const int X = Tile % Width, Y = Tile / Width;
			const int NX = X + (Dir == 1) - (Dir == 3), NY = Y + (Dir == 2) - (Dir == 0);
			const int Next = NY * Width + NX;
			return NX < 0 || NX >= Width || NY < 0 || !Valid(Next) ? -1 : Next;
		}
		int Width = 1;
		std::vector<int> Solved, Turns;
		int Source = 0, Sink = 0;
	};
}

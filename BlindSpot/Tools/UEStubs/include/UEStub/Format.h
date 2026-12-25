// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreTypes.h"
class FString; class FName; class FText;
namespace UEStub
{
	void format_string_does_not_match_its_arguments(const char*);
	enum class EArg { Int32, Int64, Float, Str, Ptr, Bad };
	template<class T> consteval EArg ArgKind()
	{
		using D = std::decay_t<T>;
		if constexpr (std::is_floating_point_v<D>) { return EArg::Float; }
		else if constexpr (std::is_integral_v<D>) { return sizeof(D) <= 4 ? EArg::Int32 : EArg::Int64; }
		else if constexpr (std::is_enum_v<D>) { return std::is_convertible_v<D, int64> ? (sizeof(D) <= 4 ? EArg::Int32 : EArg::Int64) : EArg::Bad; }
		else if constexpr (std::is_pointer_v<D>)
		{
			using P = std::remove_cv_t<std::remove_pointer_t<D>>;
			return std::is_same_v<P, wchar_t> ? EArg::Str : EArg::Ptr;
		}
		else { return EArg::Bad; }
	}
	template<class... A> struct TCheckedFormat
	{
		const TCHAR* Text;
		template<size_t N> consteval TCheckedFormat(const TCHAR (&S)[N]) : Text(S)
		{
			constexpr EArg Kinds[] = { ArgKind<A>()..., EArg::Bad };
			constexpr int Count = sizeof...(A);
			for (int K = 0; K < Count; ++K) { if (Kinds[K] == EArg::Bad) { format_string_does_not_match_its_arguments("argument type cannot be passed to a printf-style function (missing * on an FString, or .ToString() on an FName?)"); } }
			int Next = 0;
			for (size_t I = 0; I + 1 < N; ++I)
			{
				if (S[I] != L'%') { continue; }
				++I;
				if (S[I] == L'%') { continue; }
				while (S[I] == L'-' || S[I] == L'+' || S[I] == L' ' || S[I] == L'#' || S[I] == L'0') { ++I; }
				if (S[I] == L'*') { if (Next >= Count || Kinds[Next] != EArg::Int32) { format_string_does_not_match_its_arguments("* width needs an int32"); } ++Next; ++I; }
				while (S[I] >= L'0' && S[I] <= L'9') { ++I; }
				if (S[I] == L'.') { ++I; if (S[I] == L'*') { if (Next >= Count || Kinds[Next] != EArg::Int32) { format_string_does_not_match_its_arguments("* precision needs an int32"); } ++Next; ++I; } while (S[I] >= L'0' && S[I] <= L'9') { ++I; } }
				int Longs = 0;
				while (S[I] == L'l' || S[I] == L'h' || S[I] == L'z') { if (S[I] == L'l') { ++Longs; } ++I; }
				if (Next >= Count) { format_string_does_not_match_its_arguments("more placeholders than arguments"); }
				const EArg K = Kinds[Next++];
				switch (S[I])
				{
				case L'd': case L'i': case L'u': case L'x': case L'X': case L'o':
					if (K != (Longs >= 2 ? EArg::Int64 : EArg::Int32)) { format_string_does_not_match_its_arguments("integer placeholder"); } break;
				case L'c': if (K != EArg::Int32) { format_string_does_not_match_its_arguments("%c"); } break;
				case L'f': case L'F': case L'g': case L'G': case L'e': case L'E': if (K != EArg::Float) { format_string_does_not_match_its_arguments("float placeholder"); } break;
				case L's': if (K != EArg::Str) { format_string_does_not_match_its_arguments("%s needs a TCHAR pointer"); } break;
				case L'p': if (K != EArg::Ptr && K != EArg::Str) { format_string_does_not_match_its_arguments("%p"); } break;
				default: format_string_does_not_match_its_arguments("unknown placeholder");
				}
			}
			if (Next != Count) { format_string_does_not_match_its_arguments("more arguments than placeholders"); }
		}
	};
	template<class T> struct TIdentity { using Type = T; };
}

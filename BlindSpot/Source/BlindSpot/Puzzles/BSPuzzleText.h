// Conversions between engine strings and the std strings of the puzzle models.
#pragma once

#include "Containers/Array.h"
#include "Containers/StringConv.h"
#include "Containers/UnrealString.h"

#include <string>
#include <string_view>
#include <vector>

namespace BSPuzzle
{
	inline std::string ToStd(const FString& In) { return std::string(TCHAR_TO_UTF8(*In)); }
	inline FString ToFString(const std::string& In) { return FString(UTF8_TO_TCHAR(In.c_str())); }

	/** Turkish letters are all in the basic plane: one TCHAR per character. */
	inline std::u32string ToWide(const FString& In)
	{
		std::u32string Out;
		for (const TCHAR C : In) { Out += static_cast<char32_t>(C); }
		return Out;
	}

	inline FString FromWide(std::u32string_view In)
	{
		FString Out;
		for (const char32_t C : In) { Out.AppendChar(static_cast<TCHAR>(C)); }
		return Out;
	}

	inline std::vector<int> ToVector(const TArray<int32>& In) { return std::vector<int>(In.GetData(), In.GetData() + In.Num()); }
}

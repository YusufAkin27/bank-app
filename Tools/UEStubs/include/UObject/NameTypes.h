// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Containers/UnrealString.h"
enum EName : uint32 { NAME_None = 0, NAME_Actor = 1 };
enum EFindName { FNAME_Find, FNAME_Add };
class FName
{
public:
	constexpr FName() = default; constexpr FName(EName) {} constexpr FName(ENoInit) {}
	FName(const WIDECHAR* Name, EFindName = FNAME_Add); FName(const ANSICHAR* Name, EFindName = FNAME_Add);
	explicit FName(FStringView, EFindName = FNAME_Add);
	FName(const WIDECHAR* Name, int32 Number); FName(const ANSICHAR* Name, int32 Number);
	FName(FName Other, int32 Number);
	FString ToString() const; void ToString(FString& Out) const; bool IsNone() const { return Id == 0; } bool IsValid() const { return true; } int32 GetNumber() const { return Id; } void SetNumber(int32) {}
	bool operator==(FName O) const { return Id == O.Id; } bool operator==(EName) const { return Id == 0; }
	bool operator==(const ANSICHAR*) const; bool operator==(const WIDECHAR*) const;
	template<typename C> requires (std::is_same_v<C, WIDECHAR> || std::is_same_v<C, ANSICHAR>) bool operator!=(const C* O) const { return !operator==(O); }
	bool LexicalLess(const FName& O) const { return Id < O.Id; } bool FastLess(const FName& O) const { return Id < O.Id; } int32 Compare(const FName&) const { return 0; }
	// operator< is deliberately absent, as in the engine: use LexicalLess or FastLess.
	friend uint32 GetTypeHash(FName N) { return uint32(N.Id); }
private: int32 Id = 0;
};
struct FNameLexicalLess { bool operator()(const FName& A, const FName& B) const { return A.LexicalLess(B); } };
struct FNameFastLess { bool operator()(const FName& A, const FName& B) const { return A.FastLess(B); } };
inline FString LexToString(const FName& N) { return N.ToString(); }

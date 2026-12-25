// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Containers/Array.h"
#include "UEStub/Format.h"
namespace ESearchCase { enum Type { CaseSensitive, IgnoreCase }; }
namespace ESearchDir { enum Type { FromStart, FromEnd }; }
class FStringView { public: constexpr FStringView() = default; constexpr FStringView(const TCHAR* S) : D(S) {} constexpr FStringView(const TCHAR* S, int32 N) : D(S), L(N) {} FStringView(const FString&); const TCHAR* GetData() const { return D; } int32 Len() const { return L; } bool IsEmpty() const { return !L; } private: const TCHAR* D = nullptr; int32 L = 0; };
template<typename C> class TStringBuilderStub;
class FString
{
public:
	using ElementType = TCHAR;
	FString() = default; FString(const FString&) = default; FString(FString&&) = default; FString& operator=(const FString&) = default; FString& operator=(FString&&) = default;
	FString(const WIDECHAR*); FString(const ANSICHAR*); FString(const UTF8CHAR*); explicit FString(FStringView); FString(int32 Len, const TCHAR*); FString(TYPE_OF_NULLPTR) = delete;
	FString& operator=(const TCHAR*);
	const TCHAR* operator*() const { return L""; }
	static FString ConstructFromPtrSize(const WIDECHAR*, int32); static FString ConstructFromPtrSize(const ANSICHAR*, int32); static FString ConstructFromPtrSize(const UTF8CHAR*, int32);
	TCHAR& operator[](int32 I) { return Data[I]; } const TCHAR& operator[](int32 I) const { return Data[I]; }
	int32 Len() const { return Data.Num(); } bool IsEmpty() const { return true; } bool IsValidIndex(int32) const { return false; } void Empty(int32 = 0) {} void Reset(int32 = 0) {} void Reserve(int32) {}
	TArray<TCHAR>& GetCharArray() { return Data; } const TArray<TCHAR>& GetCharArray() const { return Data; }
	FString& Append(const TCHAR*, int32); FString& Append(FStringView); FString& AppendChar(TCHAR); void AppendInt(int32);
	FString& operator+=(const FString&); FString& operator+=(const TCHAR*); FString& operator+=(TCHAR);
	FString& operator/=(const TCHAR*); FString& operator/=(const FString&);
	friend FString operator+(const FString&, const FString&); friend FString operator+(const FString&, const TCHAR*); friend FString operator+(const TCHAR*, const FString&); friend FString operator+(const FString&, TCHAR);
	friend FString operator/(const FString&, const FString&); friend FString operator/(const FString&, const TCHAR*);
	friend bool operator==(const FString&, const FString&); friend bool operator==(const FString&, const TCHAR*); friend bool operator<(const FString&, const FString&);
	bool Contains(const TCHAR*, ESearchCase::Type = ESearchCase::IgnoreCase, ESearchDir::Type = ESearchDir::FromStart) const; bool Contains(const FString&, ESearchCase::Type = ESearchCase::IgnoreCase, ESearchDir::Type = ESearchDir::FromStart) const;
	int32 Find(const TCHAR*, ESearchCase::Type = ESearchCase::IgnoreCase, ESearchDir::Type = ESearchDir::FromStart, int32 = INDEX_NONE) const; int32 Find(const FString&, ESearchCase::Type = ESearchCase::IgnoreCase, ESearchDir::Type = ESearchDir::FromStart, int32 = INDEX_NONE) const;
	bool FindChar(TCHAR, int32& Index) const; bool FindLastChar(TCHAR, int32& Index) const;
	bool Equals(const FString&, ESearchCase::Type = ESearchCase::CaseSensitive) const; int32 Compare(const FString&, ESearchCase::Type = ESearchCase::CaseSensitive) const;
	bool StartsWith(const TCHAR*, ESearchCase::Type = ESearchCase::IgnoreCase) const; bool StartsWith(const FString&, ESearchCase::Type = ESearchCase::IgnoreCase) const;
	bool EndsWith(const TCHAR*, ESearchCase::Type = ESearchCase::IgnoreCase) const; bool EndsWith(const FString&, ESearchCase::Type = ESearchCase::IgnoreCase) const;
	bool Split(const FString& InS, FString* L, FString* R, ESearchCase::Type = ESearchCase::IgnoreCase, ESearchDir::Type = ESearchDir::FromStart) const;
	[[nodiscard]] FString ToUpper() const; [[nodiscard]] FString ToLower() const; [[nodiscard]] FString TrimStartAndEnd() const; [[nodiscard]] FString TrimStart() const; [[nodiscard]] FString TrimEnd() const; void TrimStartAndEndInline(); void ToLowerInline(); void ToUpperInline();
	[[nodiscard]] FString Left(int32) const; [[nodiscard]] FString Right(int32) const; [[nodiscard]] FString Mid(int32) const; [[nodiscard]] FString Mid(int32, int32) const; [[nodiscard]] FString LeftChop(int32) const; [[nodiscard]] FString RightChop(int32) const;
	void LeftInline(int32, EAllowShrinking = EAllowShrinking::Default); void MidInline(int32, int32 = 0x7fffffff, EAllowShrinking = EAllowShrinking::Default); void RightChopInline(int32, EAllowShrinking = EAllowShrinking::Default); void LeftChopInline(int32, EAllowShrinking = EAllowShrinking::Default);
	[[nodiscard]] FString Replace(const TCHAR*, const TCHAR*, ESearchCase::Type = ESearchCase::IgnoreCase) const; int32 ReplaceInline(const TCHAR*, const TCHAR*, ESearchCase::Type = ESearchCase::IgnoreCase);
	bool RemoveFromStart(const TCHAR*, ESearchCase::Type = ESearchCase::IgnoreCase); bool RemoveFromStart(const FString&, ESearchCase::Type = ESearchCase::IgnoreCase); bool RemoveFromEnd(const TCHAR*, ESearchCase::Type = ESearchCase::IgnoreCase); bool RemoveFromEnd(const FString&, ESearchCase::Type = ESearchCase::IgnoreCase);
	int32 ParseIntoArray(TArray<FString>& Out, const TCHAR* Delim, bool bCullEmpty = true) const; int32 ParseIntoArrayLines(TArray<FString>& Out, bool bCullEmpty = true) const; int32 ParseIntoArrayWS(TArray<FString>& Out, const TCHAR* Extra = nullptr, bool bCullEmpty = true) const;
	bool IsNumeric() const; bool ToBool() const; void RemoveAt(int32, int32 = 1, EAllowShrinking = EAllowShrinking::Default); void InsertAt(int32, const FString&);
	static FString FromInt(int32); static FString SanitizeFloat(double, int32 MinFractionalDigits = 1); static FString Chr(TCHAR); static FString FormatAsNumber(int32);
	template<typename R> static FString Join(const R& Range, const TCHAR* Separator) { (void)GetData(Range); return {}; }
	template<typename... A> static FString Printf(UEStub::TCheckedFormat<typename UEStub::TIdentity<A>::Type...> Fmt, A... Args) { return {}; }
	template<typename... A> FString& Appendf(UEStub::TCheckedFormat<typename UEStub::TIdentity<A>::Type...> Fmt, A... Args) { return *this; }
	friend uint32 GetTypeHash(const FString&);
	auto begin() { return Data.begin(); } auto end() { return Data.end(); } auto begin() const { return Data.begin(); } auto end() const { return Data.end(); }
private: TArray<TCHAR> Data;
};
struct FCString { static int32 Atoi(const TCHAR*); static int64 Atoi64(const TCHAR*); static float Atof(const TCHAR*); static double Atod(const TCHAR*); static int32 Strlen(const TCHAR*); static int32 Strcmp(const TCHAR*, const TCHAR*); static int32 Stricmp(const TCHAR*, const TCHAR*); static bool IsNumeric(const TCHAR*); static bool ToBool(const TCHAR*); };
struct FTCHARToUTF8 { template<class T> FTCHARToUTF8(const T&, int32 = 0); const ANSICHAR* Get() const; int32 Length() const; };
struct FUTF8ToTCHAR { FUTF8ToTCHAR(const ANSICHAR*); FUTF8ToTCHAR(const ANSICHAR*, int32); FUTF8ToTCHAR(const UTF8CHAR*, int32); const TCHAR* Get() const; int32 Length() const; operator const TCHAR*() const; };
#define TCHAR_TO_UTF8(str) (ANSICHAR*)FTCHARToUTF8((const TCHAR*)str).Get()
#define UTF8_TO_TCHAR(str) (TCHAR*)FUTF8ToTCHAR((const ANSICHAR*)str).Get()
#define TCHAR_TO_ANSI(str) (ANSICHAR*)FTCHARToUTF8((const TCHAR*)str).Get()
#define ANSI_TO_TCHAR(str) (TCHAR*)FUTF8ToTCHAR((const ANSICHAR*)str).Get()
FString LexToString(int32); FString LexToString(float); FString LexToString(double); FString LexToString(bool);
template<class T> requires (std::is_arithmetic_v<T>) void LexFromString(T&, const TCHAR*); template<class T> requires (std::is_arithmetic_v<T>) bool LexTryParseString(T&, const TCHAR*);
struct FMemory { static void* Memcpy(void*, const void*, SIZE_T); static void* Memset(void*, uint8, SIZE_T); static void* Memzero(void*, SIZE_T); static void* Memmove(void*, const void*, SIZE_T); static int32 Memcmp(const void*, const void*, SIZE_T); template<class T> static void Memzero(T& X) { static_assert(!std::is_pointer_v<T>); } static void* Malloc(SIZE_T, uint32 = 0); static void Free(void*); };
template<class T> uint32 PointerHash(const T*, uint32 = 0); uint32 HashCombine(uint32, uint32); uint32 HashCombineFast(uint32, uint32);
struct FChar { static TCHAR ToUpper(TCHAR); static TCHAR ToLower(TCHAR); static bool IsDigit(TCHAR); static bool IsAlpha(TCHAR); static bool IsAlnum(TCHAR); static bool IsWhitespace(TCHAR); static bool IsUpper(TCHAR); static bool IsLower(TCHAR); static bool IsPunct(TCHAR); static int32 ConvertCharDigitToInt(TCHAR); };

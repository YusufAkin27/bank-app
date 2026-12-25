// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include <type_traits>
#include <utility>
#include <initializer_list>
#include <cstddef>
#include <new>
typedef signed char int8; typedef short int16; typedef int int32; typedef long long int64;
typedef unsigned char uint8; typedef unsigned short uint16; typedef unsigned int uint32; typedef unsigned long long uint64;
typedef unsigned long long UPTRINT; typedef long long PTRINT; typedef size_t SIZE_T; typedef long long SSIZE_T;
typedef char ANSICHAR; typedef wchar_t WIDECHAR; typedef wchar_t TCHAR; typedef char8_t UTF8CHAR; typedef decltype(nullptr) TYPE_OF_NULLPTR;
#define TEXT_PASTE(x) L##x
#define TEXT(x) TEXT_PASTE(x)
#define FORCEINLINE inline
#define FORCENOINLINE
#define UE_NODISCARD [[nodiscard]]
#define PRAGMA_DISABLE_DEPRECATION_WARNINGS
#define PRAGMA_ENABLE_DEPRECATION_WARNINGS
#define UE_DEPRECATED(Version, Message) [[deprecated(Message)]]
enum { INDEX_NONE = -1 };
enum EForceInit { ForceInit, ForceInitToZero };
enum ENoInit { NoInit };
#ifndef UE_STUB_SHIPPING
#define UE_STUB_SHIPPING 0
#endif
#define UE_BUILD_SHIPPING UE_STUB_SHIPPING
#define UE_BUILD_TEST 0
#define UE_BUILD_DEBUG 0
#define UE_BUILD_DEVELOPMENT (!UE_STUB_SHIPPING)
#ifndef WITH_EDITOR
#define WITH_EDITOR 1
#endif
#define WITH_EDITORONLY_DATA WITH_EDITOR
#define PLATFORM_WINDOWS 1
#define PLATFORM_DESKTOP 1
#define NO_LOGGING 0
#define UE_ARRAY_COUNT(Array) (sizeof(UEStub::ArrayCountHelper(Array)) - 1)
namespace UEStub { template<class T, size_t N> char (&ArrayCountHelper(const T (&)[N]))[N + 1]; }
#define PREPROCESSOR_JOIN(x, y) x##y
#define ENUM_CLASS_FLAGS(Enum) \
	inline constexpr Enum operator|(Enum L, Enum R) { return Enum(std::underlying_type_t<Enum>(L) | std::underlying_type_t<Enum>(R)); } \
	inline constexpr Enum operator&(Enum L, Enum R) { return Enum(std::underlying_type_t<Enum>(L) & std::underlying_type_t<Enum>(R)); } \
	inline constexpr Enum operator~(Enum E) { return Enum(~std::underlying_type_t<Enum>(E)); } \
	inline Enum& operator|=(Enum& L, Enum R) { return L = L | R; } \
	inline Enum& operator&=(Enum& L, Enum R) { return L = L & R; } \
	inline constexpr bool operator!(Enum E) { return !std::underlying_type_t<Enum>(E); }
template<typename Enum> constexpr bool EnumHasAnyFlags(Enum F, Enum C) { return (std::underlying_type_t<Enum>(F) & std::underlying_type_t<Enum>(C)) != 0; }
template<typename Enum> constexpr bool EnumHasAllFlags(Enum F, Enum C) { return (std::underlying_type_t<Enum>(F) & std::underlying_type_t<Enum>(C)) == std::underlying_type_t<Enum>(C); }
template<typename T> constexpr std::remove_reference_t<T>&& MoveTemp(T&& V) noexcept { static_assert(std::is_lvalue_reference_v<T>, "MoveTemp called on an rvalue"); static_assert(!std::is_const_v<std::remove_reference_t<T>>, "MoveTemp called on a const object"); return static_cast<std::remove_reference_t<T>&&>(V); }
template<typename T> constexpr std::remove_reference_t<T>&& MoveTempIfPossible(T&& V) noexcept { return static_cast<std::remove_reference_t<T>&&>(V); }
template<typename T> constexpr T&& Forward(std::remove_reference_t<T>& V) noexcept { return static_cast<T&&>(V); }
template<typename T> constexpr T&& Forward(std::remove_reference_t<T>&& V) noexcept { return static_cast<T&&>(V); }
template<typename T> constexpr void Swap(T& A, T& B) { T C = MoveTempIfPossible(A); A = MoveTempIfPossible(B); B = MoveTempIfPossible(C); }
template<typename T> struct TNumericLimits;
#define UE_STUB_LIM(T, Lo, Hi) template<> struct TNumericLimits<T> { static constexpr T Min() { return Lo; } static constexpr T Max() { return Hi; } static constexpr T Lowest() { return Lo; } };
UE_STUB_LIM(uint8, 0, 255) UE_STUB_LIM(uint16, 0, 65535) UE_STUB_LIM(uint32, 0, 0xffffffffu) UE_STUB_LIM(uint64, 0, ~0ull)
UE_STUB_LIM(int8, -128, 127) UE_STUB_LIM(int16, -32768, 32767) UE_STUB_LIM(int32, -2147483647 - 1, 2147483647) UE_STUB_LIM(int64, -9223372036854775807ll - 1, 9223372036854775807ll)
template<> struct TNumericLimits<float> { static constexpr float Min() { return 1.175494351e-38f; } static constexpr float Max() { return 3.402823466e+38f; } static constexpr float Lowest() { return -Max(); } };
template<> struct TNumericLimits<double> { static constexpr double Min() { return 2.2250738585072014e-308; } static constexpr double Max() { return 1.7976931348623158e+308; } static constexpr double Lowest() { return -Max(); } };
#define MAX_int32 ((int32)0x7fffffff)
#define MAX_uint8 ((uint8)0xff)
#define MAX_uint32 ((uint32)0xffffffff)
#define MAX_flt (3.402823466e+38F)
#define MAX_FLT MAX_flt
#define MAX_dbl (1.7976931348623158e+308)
#define checkCode(Code) do { Code; } while (false);
#define check(expr) { if (!(expr)) { __builtin_trap(); } }
#define checkf(expr, format, ...) { if (!(expr)) { (void)FString::Printf(format, ##__VA_ARGS__); __builtin_trap(); } }
#define checkNoEntry() { __builtin_trap(); }
#define verify(expr) { if (!(expr)) { __builtin_trap(); } }
#define unimplemented() { __builtin_trap(); }
#define ensure(expr) (!!(expr))
#define ensureAlways(expr) (!!(expr))
#define ensureMsgf(expr, format, ...) (!!(expr) || ((void)FString::Printf(format, ##__VA_ARGS__), false))
#define ensureAlwaysMsgf(expr, format, ...) ensureMsgf(expr, format, ##__VA_ARGS__)
#define LIKELY(x) (x)
#define UNLIKELY(x) (x)
template<class TEnum> class TEnumAsByte { public: TEnumAsByte() = default; TEnumAsByte(TEnum V) : Value(uint8(V)) {} explicit TEnumAsByte(int32 V) : Value(uint8(V)) {} explicit TEnumAsByte(uint8 V) : Value(V) {} operator TEnum() const { return TEnum(Value); } TEnum GetValue() const { return TEnum(Value); } uint8 GetIntValue() const { return Value; } bool operator==(TEnum O) const { return TEnum(Value) == O; } private: uint8 Value = 0; };
template<typename T> requires (std::is_arithmetic_v<T> || std::is_enum_v<T>) constexpr uint32 GetTypeHash(T V) { return uint32(V); }
template<typename T> uint32 GetTypeHash(T* V) { return 0; }

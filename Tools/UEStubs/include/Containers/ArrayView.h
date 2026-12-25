// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreTypes.h"
template<typename T, size_t N> constexpr T* GetData(T (&A)[N]) { return A; }
template<typename T, size_t N> constexpr size_t GetNum(T (&)[N]) { return N; }
template<typename T> constexpr const T* GetData(std::initializer_list<T> L) { return L.begin(); }
template<typename T> constexpr size_t GetNum(std::initializer_list<T> L) { return L.size(); }
template<typename T, typename S = int32> class TArrayView
{
public:
	TArrayView() = default;
	template<typename R> requires (!std::is_same_v<std::decay_t<R>, TArrayView> && requires(R& X) { GetNum(X); { GetData(X) } -> std::convertible_to<T*>; }) TArrayView(R&& X) : D(::GetData(X)), C(S(::GetNum(X))) {}
	TArrayView(std::initializer_list<std::remove_cv_t<T>> L) requires std::is_const_v<T> : D(L.begin()), C(S(L.size())) {}
	TArrayView(T* P, S N) : D(P), C(N) {}
	T* GetData() const { return D; } S Num() const { return C; } template<class K> const T* FindByKey(const K& Key) const { (void)(D[0] == Key); return D; } template<class K> S IndexOfByKey(const K& Key) const { (void)(D[0] == Key); return 0; } template<class F> T* FindByPredicate(F P) const { (void)bool(P(D[0])); return D; } template<class F> S IndexOfByPredicate(F P) const { (void)bool(P(D[0])); return 0; } template<class F> bool ContainsByPredicate(F P) const { return bool(P(D[0])); } TArrayView Left(S) const { return *this; } bool IsEmpty() const { return !C; } bool IsValidIndex(S I) const { return I < C; }
	T& operator[](S I) const { return D[I]; } T* begin() const { return D; } T* end() const { return D + C; } T& Last(S = 0) const { return D[0]; }
	TArrayView Slice(S, S) const { return *this; } template<class K> bool Contains(const K& X) const { for (T& E : *this) { if (E == X) { return true; } } return false; }
private: T* D = nullptr; S C = 0;
};
template<typename T> using TConstArrayView = TArrayView<const T>;
template<typename T> using TArrayView64 = TArrayView<T, int64>;
template<typename T> using TConstArrayView64 = TArrayView<const T, int64>;
template<typename T> TArrayView<T> MakeArrayView(T* P, int32 N) { return { P, N }; }
template<typename R> auto MakeArrayView(R&& X) { return TArrayView<std::remove_pointer_t<decltype(GetData(X))>>(X); }

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreTypes.h"
template<typename... T> struct TTuple
{
	std::tuple<T...>* Impl = nullptr;
	TTuple() = default;
	template<typename... U> requires (sizeof...(U) == sizeof...(T) && (std::is_constructible_v<T, U&&> && ...)) TTuple(U&&...) {}
	bool operator==(const TTuple& O) const { return ((*(const T*)Impl == *(const T*)O.Impl) && ...); } template<int32 I> auto& Get() { return std::get<I>(*Impl); } template<int32 I> const auto& Get() const { return std::get<I>(*Impl); }
};
template<typename K, typename V> struct TTuple<K, V>
{
	using KeyType = K; using ValueType = V;
	K Key; V Value;
	TTuple() = default;
	template<typename A, typename B> requires (std::is_convertible_v<A&&, K> && std::is_convertible_v<B&&, V>) TTuple(A&& InK, B&& InV) : Key(Forward<A>(InK)), Value(Forward<B>(InV)) {}
	template<int32 I> auto& Get() { if constexpr (I == 0) { return Key; } else { return Value; } }
	template<int32 I> const auto& Get() const { if constexpr (I == 0) { return Key; } else { return Value; } }
	bool operator==(const TTuple&) const = default;
};
template<typename K, typename V> using TPair = TTuple<K, V>;
template<typename... T> auto MakeTuple(T&&... A) { return TTuple<std::decay_t<T>...>(Forward<T>(A)...); }
template<size_t I, typename K, typename V> decltype(auto) get(TTuple<K, V>& T) { return T.template Get<I>(); }
template<size_t I, typename K, typename V> decltype(auto) get(const TTuple<K, V>& T) { return T.template Get<I>(); }
namespace std { template<typename K, typename V> struct tuple_size<TTuple<K, V>> : integral_constant<size_t, 2> {}; template<typename K, typename V> struct tuple_element<0, TTuple<K, V>> { using type = K; }; template<typename K, typename V> struct tuple_element<1, TTuple<K, V>> { using type = V; }; }

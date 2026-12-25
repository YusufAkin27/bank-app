// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreTypes.h"
#include <functional>
template<typename F, typename... A> constexpr auto Invoke(F&& Func, A&&... Args) -> decltype(std::invoke(Forward<F>(Func), Forward<A>(Args)...)) { return std::invoke(Forward<F>(Func), Forward<A>(Args)...); }
template<typename> class TFunction; template<typename> class TFunctionRef; template<typename> class TUniqueFunction;
template<typename R, typename... P> class TFunction<R(P...)>
{
public:
	TFunction(TYPE_OF_NULLPTR = nullptr) {}
	template<typename F> requires (!std::is_same_v<std::decay_t<F>, TFunction> && std::is_invocable_r_v<R, std::decay_t<F>&, P...> && std::is_copy_constructible_v<std::decay_t<F>>) TFunction(F&&) {}
	R operator()(P...) const; explicit operator bool() const { return false; } void Reset() {} bool IsSet() const { return false; }
	friend bool operator==(const TFunction&, TYPE_OF_NULLPTR) { return true; }
};
template<typename R, typename... P> class TUniqueFunction<R(P...)>
{
public:
	TUniqueFunction(TYPE_OF_NULLPTR = nullptr) {}
	template<typename F> requires (!std::is_same_v<std::decay_t<F>, TUniqueFunction> && std::is_invocable_r_v<R, std::decay_t<F>&, P...>) TUniqueFunction(F&&) {}
	TUniqueFunction(TUniqueFunction&&) = default; TUniqueFunction(const TUniqueFunction&) = delete; R operator()(P...) const; explicit operator bool() const { return false; }
};
template<typename R, typename... P> class TFunctionRef<R(P...)>
{
public:
	template<typename F> requires (!std::is_same_v<std::decay_t<F>, TFunctionRef> && std::is_invocable_r_v<R, std::decay_t<F>&, P...>) TFunctionRef(F&&) {}
	R operator()(P...) const;
};

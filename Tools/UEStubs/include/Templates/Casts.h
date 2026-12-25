// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
namespace UEStub { template<class T> concept CInterface = requires { typename T::UClassType; }; }
template<class To, class From> requires (!requires { typename From::UEStubObjectPtr; }) To* Cast(From* Src) { static_assert(std::is_class_v<From> && sizeof(From) > 0, "Cast from an incomplete type"); static_assert(UEStub::CInterface<std::remove_const_t<To>> || sizeof(To) > 0); if constexpr (!UEStub::CInterface<std::remove_const_t<To>>) { static_assert(std::is_base_of_v<UObject, To> || UEStub::CInterface<From>, "Cast target is not a UObject"); (void)To::StaticClass(); } static_assert(!std::is_const_v<From> || std::is_const_v<To> || true); return nullptr; }
template<class To, class From> auto Cast(const From* Src) -> const To* { static_assert(sizeof(From) > 0, "Cast from an incomplete type"); if constexpr (!UEStub::CInterface<std::remove_const_t<To>>) { (void)To::StaticClass(); } return nullptr; }
template<class To, class From> To* Cast(const TObjectPtr<From>& Src) { return Cast<To>(Src.Get()); }
template<class To, class From> To* Cast(const TWeakObjectPtr<From>& Src) { return Cast<To>(Src.Get()); }
template<class To, class From> To* CastChecked(From* Src) { return Cast<To>(Src); } template<class To, class From> To* CastChecked(const TObjectPtr<From>& Src) { return Cast<To>(Src.Get()); }
template<class To, class From> To* ExactCast(From* Src) { return Cast<To>(Src); }

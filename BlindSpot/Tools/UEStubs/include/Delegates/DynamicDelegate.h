// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Delegates/Delegate.h"
class FScriptDelegate { public: void BindUFunction(UObject*, const FName&); bool IsBound() const; void Unbind(); void Clear(); UObject* GetUObject() const; };
class FMulticastScriptDelegate { public: bool IsBound() const; void Clear(); void RemoveAll(const UObject*); void Remove(const UObject*, FName); void Add(const FScriptDelegate&); void AddUnique(const FScriptDelegate&); bool Contains(const UObject*, FName) const; };
template<typename... P> class TStubDynMulticast : public FMulticastScriptDelegate
{
public:
	template<class U> void Internal_AddDynamic(U* O, typename UEStub::TMethod<false, std::type_identity_t<U>, void, P...>::Type F, FName) { static_assert(UEStub::CUObject<U>); }
	template<class U> void Internal_AddUniqueDynamic(U* O, typename UEStub::TMethod<false, std::type_identity_t<U>, void, P...>::Type F, FName) { static_assert(UEStub::CUObject<U>); }
	template<class U> void Internal_RemoveDynamic(U* O, typename UEStub::TMethod<false, std::type_identity_t<U>, void, P...>::Type F, FName) {}
	template<class U> bool Internal_IsAlreadyBound(U* O, typename UEStub::TMethod<false, std::type_identity_t<U>, void, P...>::Type F, FName) const { return false; }
	void Broadcast(P...) const;
};
template<typename R, typename... P> class TStubDynDelegate : public FScriptDelegate
{
public:
	template<class U> void Internal_BindDynamic(U* O, typename UEStub::TMethod<false, std::type_identity_t<U>, R, P...>::Type F, FName) { static_assert(UEStub::CUObject<U>); }
	R Execute(P...) const; bool ExecuteIfBound(P...) const;
};
#define AddDynamic(UserObject, FuncName) Internal_AddDynamic(UserObject, FuncName, FName(TEXT(#FuncName)))
#define AddUniqueDynamic(UserObject, FuncName) Internal_AddUniqueDynamic(UserObject, FuncName, FName(TEXT(#FuncName)))
#define RemoveDynamic(UserObject, FuncName) Internal_RemoveDynamic(UserObject, FuncName, FName(TEXT(#FuncName)))
#define IsAlreadyBound(UserObject, FuncName) Internal_IsAlreadyBound(UserObject, FuncName, FName(TEXT(#FuncName)))
#define BindDynamic(UserObject, FuncName) Internal_BindDynamic(UserObject, FuncName, FName(TEXT(#FuncName)))
#define DECLARE_DYNAMIC_MULTICAST_DELEGATE(N) class N : public TStubDynMulticast<> {};
#define DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(N, A, An) class N : public TStubDynMulticast<A> {};
#define DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(N, A, An, B, Bn) class N : public TStubDynMulticast<A, B> {};
#define DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(N, A, An, B, Bn, C, Cn) class N : public TStubDynMulticast<A, B, C> {};
#define DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(N, A, An, B, Bn, C, Cn, D, Dn) class N : public TStubDynMulticast<A, B, C, D> {};
#define DECLARE_DYNAMIC_MULTICAST_DELEGATE_FiveParams(N, A, An, B, Bn, C, Cn, D, Dn, E, En) class N : public TStubDynMulticast<A, B, C, D, E> {};
#define DECLARE_DYNAMIC_MULTICAST_DELEGATE_SixParams(N, A, An, B, Bn, C, Cn, D, Dn, E, En, F, Fn) class N : public TStubDynMulticast<A, B, C, D, E, F> {};
#define DECLARE_DYNAMIC_DELEGATE(N) class N : public TStubDynDelegate<void> {};
#define DECLARE_DYNAMIC_DELEGATE_OneParam(N, A, An) class N : public TStubDynDelegate<void, A> {};
#define DECLARE_DYNAMIC_DELEGATE_RetVal(R, N) class N : public TStubDynDelegate<R> {};

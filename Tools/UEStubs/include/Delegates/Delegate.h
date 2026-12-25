// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/NameTypes.h"
#include "Templates/SharedPointer.h"
#include "Templates/Tuple.h"
#include "Templates/Function.h"
#include "UObject/WeakObjectPtrTemplates.h"
class FDelegateHandle { public: bool IsValid() const { return Id != 0; } void Reset() { Id = 0; } bool operator==(const FDelegateHandle&) const = default; friend uint32 GetTypeHash(const FDelegateHandle&) { return 0; } private: uint64 Id = 0; };
template<typename Sig> class TDelegate; template<typename Sig> class TMulticastDelegate;
namespace UEStub
{
	template<bool bConst, class C, class R, class... A> struct TMethod { using Type = R (C::*)(A...); };
	template<class C, class R, class... A> struct TMethod<true, C, R, A...> { using Type = R (C::*)(A...) const; };
	template<class T> concept CUObject = std::is_base_of_v<UObject, T>;
}
template<typename R, typename... P> class TDelegate<R(P...)>
{
public:
	using RetValType = R; template<class U, class... V> using TMethodPtr = typename UEStub::TMethod<false, U, R, P..., V...>::Type; template<class U, class... V> using TConstMethodPtr = typename UEStub::TMethod<true, U, R, P..., V...>::Type;
	TDelegate(TYPE_OF_NULLPTR = nullptr) {}
	template<class U, class B, class... V> static TDelegate CreateUObject(U* O, R (B::*F)(P..., std::decay_t<V>...), V&&... Vars) { static_assert(UEStub::CUObject<U> && std::is_base_of_v<B, U> && !std::is_const_v<U>); return {}; }
	template<class U, class B, class... V> static TDelegate CreateUObject(U* O, R (B::*F)(P..., std::decay_t<V>...) const, V&&... Vars) { static_assert(UEStub::CUObject<std::remove_const_t<U>> && std::is_base_of_v<B, U>); return {}; }
	template<class U, class B, class... V> static TDelegate CreateRaw(U* O, R (B::*F)(P..., std::decay_t<V>...), V&&...) { return {}; }
	template<class U, class B, class... V> static TDelegate CreateRaw(U* O, R (B::*F)(P..., std::decay_t<V>...) const, V&&...) { return {}; }
	template<class U, class B, class... V> static TDelegate CreateSP(U* O, R (B::*F)(P..., std::decay_t<V>...), V&&...) { return {}; }
	template<class F, class... V> requires std::is_invocable_r_v<R, F&, P..., std::decay_t<V>&...> static TDelegate CreateLambda(F&&, V&&...) { return {}; }
	template<class U, class F, class... V> requires std::is_invocable_r_v<R, F&, P..., std::decay_t<V>&...> static TDelegate CreateWeakLambda(U* O, F&&, V&&...) { static_assert(UEStub::CUObject<std::remove_const_t<U>>); return {}; }
	template<class... V> static TDelegate CreateStatic(R (*)(P..., std::decay_t<V>...), V&&...) { return {}; }
	template<class U> static TDelegate CreateUFunction(U* O, const FName&) { return {}; }
	template<class... T> void BindUObject(T&&... A) { *this = CreateUObject(Forward<T>(A)...); } template<class... T> void BindRaw(T&&... A) { *this = CreateRaw(Forward<T>(A)...); } template<class... T> void BindSP(T&&... A) { *this = CreateSP(Forward<T>(A)...); } template<class... T> void BindLambda(T&&... A) { *this = CreateLambda(Forward<T>(A)...); } template<class... T> void BindWeakLambda(T&&... A) { *this = CreateWeakLambda(Forward<T>(A)...); } template<class... T> void BindStatic(T&&... A) { *this = CreateStatic(Forward<T>(A)...); }
	R Execute(P...) const; bool ExecuteIfBound(P...) const requires std::is_void_v<R>; bool IsBound() const; void Unbind(); FDelegateHandle GetHandle() const;
};
template<typename... P> class TMulticastDelegate<void(P...)>
{
public:
	using FDelegate = TDelegate<void(P...)>;
	FDelegateHandle Add(FDelegate&&); FDelegateHandle Add(const FDelegate&);
	template<class... T> FDelegateHandle AddUObject(T&&... A) { return Add(FDelegate::CreateUObject(Forward<T>(A)...)); } template<class... T> FDelegateHandle AddRaw(T&&... A) { return Add(FDelegate::CreateRaw(Forward<T>(A)...)); } template<class... T> FDelegateHandle AddSP(T&&... A) { return Add(FDelegate::CreateSP(Forward<T>(A)...)); } template<class... T> FDelegateHandle AddLambda(T&&... A) { return Add(FDelegate::CreateLambda(Forward<T>(A)...)); } template<class... T> FDelegateHandle AddWeakLambda(T&&... A) { return Add(FDelegate::CreateWeakLambda(Forward<T>(A)...)); } template<class... T> FDelegateHandle AddStatic(T&&... A) { return Add(FDelegate::CreateStatic(Forward<T>(A)...)); }
	bool Remove(FDelegateHandle); int32 RemoveAll(const void*); void Clear(); bool IsBound() const; void Broadcast(P...) const;
};
template<typename Sig> using TTSMulticastDelegate = TMulticastDelegate<Sig>;
#define DECLARE_DELEGATE(N) typedef TDelegate<void()> N;
#define DECLARE_DELEGATE_OneParam(N, A) typedef TDelegate<void(A)> N;
#define DECLARE_DELEGATE_TwoParams(N, A, B) typedef TDelegate<void(A, B)> N;
#define DECLARE_DELEGATE_ThreeParams(N, A, B, C) typedef TDelegate<void(A, B, C)> N;
#define DECLARE_DELEGATE_RetVal(R, N) typedef TDelegate<R()> N;
#define DECLARE_DELEGATE_RetVal_OneParam(R, N, A) typedef TDelegate<R(A)> N;
#define DECLARE_MULTICAST_DELEGATE(N) typedef TMulticastDelegate<void()> N;
#define DECLARE_MULTICAST_DELEGATE_OneParam(N, A) typedef TMulticastDelegate<void(A)> N;
#define DECLARE_MULTICAST_DELEGATE_TwoParams(N, A, B) typedef TMulticastDelegate<void(A, B)> N;
#define DECLARE_MULTICAST_DELEGATE_ThreeParams(N, A, B, C) typedef TMulticastDelegate<void(A, B, C)> N;
#define DECLARE_EVENT(O, N) class N : public TMulticastDelegate<void()> { friend class O; };
#define DECLARE_EVENT_OneParam(O, N, A) class N : public TMulticastDelegate<void(A)> { friend class O; };
typedef TDelegate<void()> FSimpleDelegate; typedef TMulticastDelegate<void()> FSimpleMulticastDelegate;

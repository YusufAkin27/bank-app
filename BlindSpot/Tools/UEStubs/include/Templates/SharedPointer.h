// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreTypes.h"
enum class ESPMode : uint8 { NotThreadSafe = 0, ThreadSafe = 1 };
template<class T, ESPMode M = ESPMode::ThreadSafe> class TSharedPtr; template<class T, ESPMode M = ESPMode::ThreadSafe> class TWeakPtr;
template<class T> struct TRawPtrProxy { T* P; };
template<class T> struct TSharedRefProxy { T* P; };
template<class T, ESPMode M = ESPMode::ThreadSafe> class TSharedRef
{
public:
	template<class U> requires std::is_convertible_v<U*, T*> explicit TSharedRef(U* In) : P(In) {}
	template<class U> requires std::is_convertible_v<U*, T*> TSharedRef(const TRawPtrProxy<U>& In) : P(In.P) {}
	template<class U> requires std::is_convertible_v<U*, T*> TSharedRef(const TSharedRef<U, M>& O) : P(&O.Get()) {}
	T& Get() const { return *P; } T& operator*() const { return *P; } T* operator->() const { return P; } TWeakPtr<T, M> ToWeakPtr() const { return *this; } TSharedPtr<T, M> ToSharedPtr() const { return *this; }
	template<class U> bool operator==(const TSharedRef<U, M>& O) const { return P == &O.Get(); }
private: T* P;
};
template<class T, ESPMode M> class TSharedPtr
{
public:
	TSharedPtr(TYPE_OF_NULLPTR = nullptr) {}
	template<class U> requires std::is_convertible_v<U*, T*> explicit TSharedPtr(U* In) : P(In) {}
	template<class U> requires std::is_convertible_v<U*, T*> TSharedPtr(const TRawPtrProxy<U>& In) : P(In.P) {}
	template<class U> requires std::is_convertible_v<U*, T*> TSharedPtr(const TSharedRef<U, M>& O) : P(&O.Get()) {}
	template<class U> requires std::is_convertible_v<U*, T*> TSharedPtr(const TSharedPtr<U, M>& O) : P(O.Get()) {}
	TSharedPtr(const TSharedPtr&) = default; TSharedPtr& operator=(const TSharedPtr&) = default; TSharedPtr& operator=(TYPE_OF_NULLPTR) { P = nullptr; return *this; }
	TSharedRef<T, M> ToSharedRef() const { return TSharedRef<T, M>(P); } T* Get() const { return P; } explicit operator bool() const { return P != nullptr; } bool IsValid() const { return P != nullptr; } void Reset() { P = nullptr; }
	template<class D = T> D& operator*() const { return *P; } T* operator->() const { return P; }
	friend bool operator==(const TSharedPtr& A, const TSharedPtr& B) { return A.P == B.P; } friend bool operator==(const TSharedPtr& A, TYPE_OF_NULLPTR) { return !A.P; }
private: T* P = nullptr;
};
template<class T, ESPMode M> class TWeakPtr { public: TWeakPtr(TYPE_OF_NULLPTR = nullptr) {} template<class U> requires std::is_convertible_v<U*, T*> TWeakPtr(const TSharedRef<U, M>&) {} template<class U> requires std::is_convertible_v<U*, T*> TWeakPtr(const TSharedPtr<U, M>&) {} TSharedPtr<T, M> Pin() const { return nullptr; } bool IsValid() const { return false; } void Reset() {} };
template<class T, ESPMode M = ESPMode::ThreadSafe, typename... A> TSharedRef<T, M> MakeShared(A&&... Args) { return TSharedRef<T, M>(new T(Forward<A>(Args)...)); }
template<class T> TRawPtrProxy<T> MakeShareable(T* P) { return { P }; }
template<class To, class From, ESPMode M> TSharedRef<To, M> StaticCastSharedRef(const TSharedRef<From, M>& R) { return TSharedRef<To, M>(static_cast<To*>(&R.Get())); }
template<class To, class From, ESPMode M> TSharedPtr<To, M> StaticCastSharedPtr(const TSharedPtr<From, M>& R) { return TSharedPtr<To, M>(static_cast<To*>(R.Get())); }
template<class T, ESPMode M = ESPMode::ThreadSafe> class TSharedFromThis { public: TSharedRef<T, M> AsShared(); TSharedRef<const T, M> AsShared() const; TWeakPtr<T, M> AsWeak(); TSharedPtr<T, M> SharedThisStub(); protected: template<class O> static TSharedRef<O, M> SharedThis(O* This) { return TSharedRef<O, M>(This); } };
template<typename T> class TUniquePtr { public: TUniquePtr(TYPE_OF_NULLPTR = nullptr) {} explicit TUniquePtr(T* In) : P(In) {} TUniquePtr(TUniquePtr&&) = default; TUniquePtr& operator=(TUniquePtr&&) = default; TUniquePtr(const TUniquePtr&) = delete; ~TUniquePtr() { delete P; } T* Get() const { return P; } T* operator->() const { return P; } T& operator*() const { return *P; } explicit operator bool() const { return P; } bool IsValid() const { return P; } void Reset(T* = nullptr) {} T* Release() { return P; } private: T* P = nullptr; };
template<typename T, typename... A> TUniquePtr<T> MakeUnique(A&&... Args) { return TUniquePtr<T>(new T(Forward<A>(Args)...)); }
template<typename T> struct TOptional { TOptional() = default; TOptional(const T& V) {} TOptional(T&& V) {} bool IsSet() const { return P; } explicit operator bool() const { return P; } T& GetValue() { return *P; } const T& GetValue() const { return *P; } T* operator->() { return P; } const T* operator->() const { return P; } T& operator*() { return *P; } const T& operator*() const { return *P; } T Get(const T& D) const { return D; } void Reset() {} template<class... A> T& Emplace(A&&... X) { return *new T(Forward<A>(X)...); } TOptional& operator=(const T&) { return *this; } T* P = nullptr; };

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Containers/Array.h"
#include "Containers/Set.h"
#include "Templates/Tuple.h"
template<typename KeyType, typename ValueType> class TMap
{
	template<class K> static void Hash(const K& Key) { (void)uint32(GetTypeHash(Key)); (void)(Key == Key); }
public:
	using ElementType = TPair<KeyType, ValueType>;
	TMap() = default; TMap(const TMap&) = default; TMap(TMap&&) = default; TMap(std::initializer_list<TPair<KeyType, ValueType>>) {}
	TMap& operator=(const TMap&) = default; TMap& operator=(TMap&&) = default; TMap& operator=(std::initializer_list<TPair<KeyType, ValueType>>) { return *this; }
	int32 Num() const { return 0; } bool IsEmpty() const { return true; } void Empty(int32 = 0) {} void Reset() {} void Reserve(int32) {} void Shrink() {} void Compact() {}
	ValueType& Add(const KeyType& K, const ValueType& V) { Hash(K); return E->Value; } ValueType& Add(const KeyType& K, ValueType&& V) { Hash(K); return E->Value; }
	ValueType& Add(KeyType&& K, const ValueType& V) { Hash(K); return E->Value; } ValueType& Add(KeyType&& K, ValueType&& V) { Hash(K); return E->Value; }
	ValueType& Add(const KeyType& K) { Hash(K); return E->Value; } ValueType& Add(KeyType&& K) { Hash(K); return E->Value; }
	template<typename A, typename B> ValueType& Emplace(A&& K, B&& V) { return Add(KeyType(Forward<A>(K)), ValueType(Forward<B>(V))); }
	template<typename A> ValueType& Emplace(A&& K) { return Add(KeyType(Forward<A>(K))); }
	int32 Remove(const KeyType&) { return 0; } bool RemoveAndCopyValue(const KeyType&, ValueType&) { return false; }
	ValueType* Find(const KeyType& K) { Hash(K); return nullptr; } const ValueType* Find(const KeyType& K) const { Hash(K); return nullptr; }
	const KeyType* FindKey(const ValueType&) const { return nullptr; }
	ValueType& FindOrAdd(const KeyType& K) { return Add(K); } ValueType& FindOrAdd(KeyType&& K) { return Add(K); }
	ValueType& FindOrAdd(const KeyType& K, const ValueType&) { return Add(K); }
	ValueType FindRef(const KeyType& K) const { Hash(K); return ValueType(); } ValueType FindRef(const KeyType& K, ValueType Default) const { return Default; }
	ValueType& FindChecked(const KeyType&) { return E->Value; } const ValueType& FindChecked(const KeyType&) const { return E->Value; }
	bool Contains(const KeyType& K) const { Hash(K); return false; }
	ValueType& operator[](const KeyType&) { return E->Value; } const ValueType& operator[](const KeyType&) const { return E->Value; }
	void Append(const TMap&) {} void Append(TMap&&) {}
	template<typename A> int32 GetKeys(TArray<KeyType, A>&) const { return 0; } template<typename A> void GenerateKeyArray(TArray<KeyType, A>&) const {} template<typename A> void GenerateValueArray(TArray<ValueType, A>&) const {}
	template<typename P> void KeySort(const P& Pred) { const KeyType& A = E->Key; (void)bool(Pred(UEStub::Deref(A), UEStub::Deref(A))); }
	template<typename P> void ValueSort(const P& Pred) { const ValueType& A = E->Value; (void)bool(Pred(UEStub::Deref(A), UEStub::Deref(A))); }
	template<bool bConst> struct TIt { using El = std::conditional_t<bConst, const ElementType, ElementType>; El* P; El& operator*() const { return *P; } El* operator->() const { return P; } explicit operator bool() const { return false; } TIt& operator++() { return *this; } bool operator!=(const TIt&) const { return false; } std::conditional_t<bConst, const KeyType, KeyType>& Key() const { return P->Key; } std::conditional_t<bConst, const ValueType, ValueType>& Value() const { return P->Value; } void RemoveCurrent() requires(!bConst) {} };
	using TIterator = TIt<false>; using TConstIterator = TIt<true>;
	TIterator CreateIterator() { return { E }; } TConstIterator CreateConstIterator() const { return { E }; }
	TIterator begin() { return { E }; } TIterator end() { return { E }; } TConstIterator begin() const { return { E }; } TConstIterator end() const { return { E }; }
private: ElementType* E = nullptr;
};

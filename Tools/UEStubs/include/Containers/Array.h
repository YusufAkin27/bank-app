// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreTypes.h"
#include "Templates/Function.h"
#include "Containers/ArrayView.h"
#include "Algo/Sort.h"
enum class EAllowShrinking : uint8 { No, Yes, Default = Yes };
class FHeapAllocator; class FDefaultAllocator;
template<uint32 N> class TInlineAllocator {}; template<uint32 N> class TFixedAllocator {}; template<int> class TSizedDefaultAllocator {};
using FDefaultAllocator64 = TSizedDefaultAllocator<64>;
template<typename T, typename Allocator> struct TArraySize { using Type = int32; };
template<typename T> struct TArraySize<T, FDefaultAllocator64> { using Type = int64; };
template<typename T, typename Allocator = FDefaultAllocator>
class TArray
{
public:
	using ElementType = T; using SizeType = typename TArraySize<T, Allocator>::Type;
	TArray() = default;
	TArray(std::initializer_list<T>) {}
	TArray(const T* Ptr, SizeType Count);
	TArray(const TArray&) {}
	TArray(TArray&&) noexcept {}
	template<typename OtherElement, typename OtherAllocator> requires (std::is_constructible_v<T, const OtherElement&> && (std::is_same_v<T, OtherElement> || std::is_convertible_v<OtherElement*, T*>)) explicit TArray(const TArray<OtherElement, OtherAllocator>&) {}
	TArray& operator=(const TArray&) { return *this; }
	TArray& operator=(TArray&&) noexcept { return *this; }
	TArray& operator=(std::initializer_list<T>) { return *this; }
	template<typename OtherAllocator> TArray& operator=(const TArray<T, OtherAllocator>&) { return *this; }
	T* GetData() { return Data; } const T* GetData() const { return Data; }
	SizeType Num() const { return Count; } SizeType Max() const { return Count; }
	uint32 GetTypeSize() const { return sizeof(T); }
	bool IsEmpty() const { return Count == 0; }
	bool IsValidIndex(SizeType Index) const { return Index >= 0 && Index < Count; }
	T& operator[](SizeType Index) { return Data[Index]; } const T& operator[](SizeType Index) const { return Data[Index]; }
	T Pop(EAllowShrinking = EAllowShrinking::Default) { return MoveTempIfPossible(Data[0]); }
	void Push(T&& Item) {} void Push(const T& Item) {}
	T& Top() { return Data[0]; } const T& Top() const { return Data[0]; }
	T& Last(SizeType IndexFromTheEnd = 0) { return Data[0]; } const T& Last(SizeType IndexFromTheEnd = 0) const { return Data[0]; }
	bool Find(const T& Item, SizeType& Index) const { return false; }
	SizeType Find(const T& Item) const { for (SizeType I = 0; I < Count; ++I) { if (Data[I] == Item) { return I; } } return INDEX_NONE; }
	SizeType FindLast(const T& Item) const { return Find(Item); }
	template<typename Predicate> SizeType IndexOfByPredicate(Predicate Pred) const { for (SizeType I = 0; I < Count; ++I) { if (::Invoke(Pred, Data[I])) { return I; } } return INDEX_NONE; }
	template<typename KeyType> SizeType IndexOfByKey(const KeyType& Key) const { for (SizeType I = 0; I < Count; ++I) { if (Data[I] == Key) { return I; } } return INDEX_NONE; }
	template<typename KeyType> const T* FindByKey(const KeyType& Key) const { return const_cast<TArray*>(this)->FindByKey(Key); }
	template<typename KeyType> T* FindByKey(const KeyType& Key) { for (SizeType I = 0; I < Count; ++I) { if (Data[I] == Key) { return &Data[I]; } } return nullptr; }
	template<typename Predicate> const T* FindByPredicate(Predicate Pred) const { return const_cast<TArray*>(this)->FindByPredicate(Pred); }
	template<typename Predicate> T* FindByPredicate(Predicate Pred) { for (SizeType I = 0; I < Count; ++I) { if (::Invoke(Pred, Data[I])) { return &Data[I]; } } return nullptr; }
	template<typename Predicate> TArray FilterByPredicate(Predicate Pred) const { for (SizeType I = 0; I < Count; ++I) { (void)::Invoke(Pred, Data[I]); } return *this; }
	template<typename ComparisonType> bool Contains(const ComparisonType& Item) const { for (SizeType I = 0; I < Count; ++I) { if (Data[I] == Item) { return true; } } return false; }
	template<typename Predicate> bool ContainsByPredicate(Predicate Pred) const { return FindByPredicate(Pred) != nullptr; }
	bool operator==(const TArray& Other) const { return Count == 0 || Data[0] == Other.Data[0]; }
	SizeType AddUninitialized(SizeType N = 1); SizeType AddZeroed(SizeType N = 1); SizeType AddDefaulted(SizeType N = 1) { new (Data) T(); return 0; }
	T& AddDefaulted_GetRef() { new (Data) T(); return Data[0]; }
	T& AddZeroed_GetRef() { return Data[0]; }
	SizeType Insert(const T& Item, SizeType Index) { return 0; } SizeType Insert(T&& Item, SizeType Index) { return 0; }
	void InsertDefaulted(SizeType Index, SizeType N = 1) {}
	void RemoveAt(SizeType Index, EAllowShrinking = EAllowShrinking::Default) {}
	template<typename CountType> requires std::is_integral_v<CountType> void RemoveAt(SizeType Index, CountType N, EAllowShrinking = EAllowShrinking::Default) {}
	void RemoveAtSwap(SizeType Index, EAllowShrinking = EAllowShrinking::Default) {}
	void Reset(SizeType NewSize = 0) {} void Empty(SizeType Slack = 0) {}
	void SetNum(SizeType N, EAllowShrinking = EAllowShrinking::Default) { new (Data) T(); }
	void SetNumZeroed(SizeType N, EAllowShrinking = EAllowShrinking::Default) {}
	void SetNumUninitialized(SizeType N, EAllowShrinking = EAllowShrinking::Default) {}
	template<typename OtherElement, typename OtherAllocator> requires std::is_constructible_v<T, const OtherElement&> void Append(const TArray<OtherElement, OtherAllocator>& Source) {}
	void Append(const T* Ptr, SizeType N) {} void Append(std::initializer_list<T>) {}
	template<typename Range> requires requires(const Range& R) { GetData(R); GetNum(R); } void Append(const Range&) {}
	TArray& operator+=(const TArray&) { return *this; } TArray& operator+=(TArray&&) { return *this; }
	template<typename... Args> SizeType Emplace(Args&&... A) { new (Data) T(Forward<Args>(A)...); return 0; }
	template<typename... Args> T& Emplace_GetRef(Args&&... A) { new (Data) T(Forward<Args>(A)...); return Data[0]; }
	SizeType Add(T&& Item) { return 0; } SizeType Add(const T& Item) { return 0; }
	T& Add_GetRef(T&& Item) { return Data[0]; } T& Add_GetRef(const T& Item) { return Data[0]; }
	SizeType AddUnique(T&& Item) { return Find(Item); } SizeType AddUnique(const T& Item) { return Find(Item); }
	void Reserve(SizeType N) {} void Shrink() {} void Init(const T& Element, SizeType N) {}
	SizeType RemoveSingle(const T& Item) { return Find(Item); } SizeType Remove(const T& Item) { return Find(Item); }
	template<class Predicate> SizeType RemoveAll(const Predicate& Pred) { for (SizeType I = 0; I < Count; ++I) { if (::Invoke(Pred, Data[I])) { return I; } } return 0; }
	template<class Predicate> SizeType RemoveAllSwap(const Predicate& Pred, EAllowShrinking = EAllowShrinking::Default) { return RemoveAll(Pred); }
	void SwapMemory(SizeType, SizeType) {} void Swap(SizeType, SizeType) {}
	void Sort() { UEStub::SortDeref(Data, Count); }
	template<class Predicate> void Sort(const Predicate& Pred) { UEStub::SortDeref(Data, Count, Pred); }
	template<class Predicate> void StableSort(const Predicate& Pred) { UEStub::SortDeref(Data, Count, Pred); }
	T* begin() { return Data; } const T* begin() const { return Data; } T* end() { return Data + Count; } const T* end() const { return Data + Count; }
	struct TIterator { TArray& A; T& operator*() const { return A[0]; } T* operator->() const { return &A[0]; } explicit operator bool() const { return false; } TIterator& operator++() { return *this; } int32 GetIndex() const { return 0; } void RemoveCurrent() {} };
	TIterator CreateIterator() { return { *this }; }
private:
	T* Data = nullptr; SizeType Count = 0;
};
template<typename T> using TArray64 = TArray<T, FDefaultAllocator64>;
template<typename T, typename A> T* GetData(TArray<T, A>& X) { return X.GetData(); }
template<typename T, typename A> const T* GetData(const TArray<T, A>& X) { return X.GetData(); }
template<typename T, typename A> auto GetNum(const TArray<T, A>& X) { return X.Num(); }

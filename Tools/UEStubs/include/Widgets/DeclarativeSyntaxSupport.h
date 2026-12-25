// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include <tuple>
#include "Widgets/SWidget.h"
#define SLATE_BEGIN_ARGS(W) public: struct FArguments { typedef FArguments WidgetArgsType; typedef W WidgetType; FArguments()
#define SLATE_ARGUMENT(T, N) T _##N{}; WidgetArgsType& N(T In) { _##N = In; return *this; }
#define SLATE_ATTRIBUTE(T, N) T _##N{}; WidgetArgsType& N(T In) { _##N = In; return *this; }
#define SLATE_END_ARGS() };
namespace UEStub { template<class W, class... Q> struct TNew { std::tuple<Q...> Args; TSharedRef<W> operator<<=(const typename W::FArguments& A) const { auto R = MakeShared<W>(); std::apply([&R, &A](const auto&... V) { R->Construct(A, V...); }, Args); return R; } }; template<class W, class... Q> TNew<W, std::decay_t<Q>...> MakeNew(Q&&... V) { return { std::tuple<std::decay_t<Q>...>(V...) }; } }
#define SNew(W, ...) UEStub::MakeNew<W>(__VA_ARGS__) <<= typename W::FArguments()
#define SAssignNew(V, W, ...) V = UEStub::MakeNew<W>(__VA_ARGS__) <<= typename W::FArguments()

// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/NameTypes.h"
struct TStatId {};
#define DECLARE_CYCLE_STAT(CounterName, StatId, GroupId) struct FStat_##StatId {};
#define DECLARE_STATS_GROUP(GroupDesc, GroupId, GroupCat) struct FStatGroup_##GroupId {};
#define SCOPE_CYCLE_COUNTER(Stat) (void)sizeof(FStat_##Stat);
#define QUICK_SCOPE_CYCLE_COUNTER(Stat)
#define RETURN_QUICK_DECLARE_CYCLE_STAT(StatId, GroupId) (void)sizeof(FStatGroup_##GroupId*); return TStatId();
#define TRACE_CPUPROFILER_EVENT_SCOPE(Name)
#define GET_STATID(StatId) (TStatId())
struct FStatGroup_STATGROUP_Tickables {};

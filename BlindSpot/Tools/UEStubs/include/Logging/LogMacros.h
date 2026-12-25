// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Containers/UnrealString.h"
namespace ELogVerbosity { enum Type : uint8 { NoLogging = 0, Fatal, Error, Warning, Display, Log, Verbose, VeryVerbose, All = VeryVerbose }; }
struct FLogCategoryBase {};
#define DECLARE_LOG_CATEGORY_EXTERN(CategoryName, DefaultVerbosity, CompileTimeVerbosity) extern struct FLogCategory##CategoryName : public FLogCategoryBase { static constexpr auto D = ELogVerbosity::DefaultVerbosity; static constexpr auto C = ELogVerbosity::CompileTimeVerbosity; } CategoryName;
#define DEFINE_LOG_CATEGORY(CategoryName) FLogCategory##CategoryName CategoryName;
#define DEFINE_LOG_CATEGORY_STATIC(CategoryName, DefaultVerbosity, CompileTimeVerbosity) static struct FLogCategory##CategoryName : public FLogCategoryBase {} CategoryName;
#define UE_LOG(CategoryName, Verbosity, Format, ...) do { [[maybe_unused]] const FLogCategoryBase& LogCatStub = CategoryName; (void)ELogVerbosity::Verbosity; (void)FString::Printf(Format, ##__VA_ARGS__); } while (false)
#define UE_CLOG(Condition, CategoryName, Verbosity, Format, ...) do { if (Condition) { UE_LOG(CategoryName, Verbosity, Format, ##__VA_ARGS__); } } while (false)
DECLARE_LOG_CATEGORY_EXTERN(LogTemp, Log, All)

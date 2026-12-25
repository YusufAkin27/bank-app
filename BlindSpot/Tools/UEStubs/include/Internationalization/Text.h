// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/NameTypes.h"
#include "Containers/Map.h"
#include "Templates/SharedPointer.h"
struct FNumberFormattingOptions { FNumberFormattingOptions& SetMaximumFractionalDigits(int32); FNumberFormattingOptions& SetMinimumFractionalDigits(int32); FNumberFormattingOptions& SetUseGrouping(bool); FNumberFormattingOptions& SetMinimumIntegralDigits(int32); };
class FCulture; typedef TSharedPtr<FCulture, ESPMode::ThreadSafe> FCulturePtr;
class FFormatArgumentValue { public: FFormatArgumentValue(); FFormatArgumentValue(int32); FFormatArgumentValue(uint32); FFormatArgumentValue(int64); FFormatArgumentValue(uint64); FFormatArgumentValue(float); FFormatArgumentValue(double); FFormatArgumentValue(const class FText&); };
typedef TMap<FString, FFormatArgumentValue> FFormatNamedArguments; typedef TArray<FFormatArgumentValue> FFormatOrderedArguments;
class FTextFormat { public: FTextFormat(); FTextFormat(const class FText&); static FTextFormat FromString(const FString&); };
class FText
{
public:
	FText(); FText(const FText&) = default; FText& operator=(const FText&) = default;
	static const FText& GetEmpty(); static FText FromName(const FName&); static FText FromString(const FString&); static FText FromString(FString&&); static FText AsCultureInvariant(const FString&); static FText FromStringView(FStringView);
	static FText AsNumber(float, const FNumberFormattingOptions* = nullptr, const FCulturePtr& = nullptr); static FText AsNumber(double, const FNumberFormattingOptions* = nullptr, const FCulturePtr& = nullptr); static FText AsNumber(int32, const FNumberFormattingOptions* = nullptr, const FCulturePtr& = nullptr); static FText AsNumber(uint32, const FNumberFormattingOptions* = nullptr, const FCulturePtr& = nullptr); static FText AsNumber(int64, const FNumberFormattingOptions* = nullptr, const FCulturePtr& = nullptr);
	static FText AsPercent(float, const FNumberFormattingOptions* = nullptr, const FCulturePtr& = nullptr);
	static FText Format(FTextFormat, const FFormatNamedArguments&); static FText Format(FTextFormat, const FFormatOrderedArguments&);
	template<typename... A> requires ((std::is_constructible_v<FFormatArgumentValue, A> && ...) && sizeof...(A) > 0) static FText Format(FTextFormat, A&&...) { return FText(); }
	const FString& ToString() const; bool IsEmpty() const; bool EqualTo(const FText&) const; bool IdenticalTo(const FText&) const; FText ToUpper() const; FText ToLower() const; int32 CompareTo(const FText&) const;
	// operator== is deliberately absent, as in the engine: use EqualTo.
};
#define INVTEXT(InTextLiteral) FText::AsCultureInvariant(TEXT(InTextLiteral))
#define LOCTEXT(InKey, InTextLiteral) FText::FromString(TEXT(InTextLiteral))
#define NSLOCTEXT(InNamespace, InKey, InTextLiteral) FText::FromString(TEXT(InTextLiteral))

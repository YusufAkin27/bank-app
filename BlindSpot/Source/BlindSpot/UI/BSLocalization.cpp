#include "UI/BSLocalization.h"

#include "BlindSpot.h"
#include "Core/Logic/SettingsModel.h"
#include "Internationalization/Culture.h"
#include "Internationalization/Internationalization.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/Csv/CsvParser.h"

namespace
{
	struct FTables
	{
		TMap<FName, FText> Turkish;
		TMap<FName, FText> English;
		TSet<FName> Reported;
		bool bLoaded = false;
	};

	FTables GTables;
	FString GLanguage = TEXT("tr");
	FBSOnLanguageChanged GLanguageChanged;

	void LoadTable(const TCHAR* File, TMap<FName, FText>& Out)
	{
		Out.Reset();
		const FString Path = FPaths::ProjectContentDir() / TEXT("BlindSpot/Localization") / File;
		TArray<uint8> Bytes;
		if (!FFileHelper::LoadFileToArray(Bytes, *Path))
		{
			UE_LOG(LogBlindSpot, Error, TEXT("String table missing: %s. Is BlindSpot/Localization staged?"), *Path);
			return;
		}

		// Decoded explicitly: the files carry no byte order mark.
		const int32 Skip = Bytes.Num() >= 3 && Bytes[0] == 0xEF && Bytes[1] == 0xBB && Bytes[2] == 0xBF ? 3 : 0;
		const FUTF8ToTCHAR Converted(reinterpret_cast<const ANSICHAR*>(Bytes.GetData() + Skip), Bytes.Num() - Skip);
		const FString Source = FString::ConstructFromPtrSize(Converted.Get(), Converted.Length());

		const FCsvParser Parser(Source);
		const FCsvParser::FRows& Rows = Parser.GetRows();
		for (int32 Row = 1; Row < Rows.Num(); ++Row)
		{
			if (Rows[Row].Num() < 2 || FCString::Strlen(Rows[Row][0]) == 0) { continue; }
			FString Value(Rows[Row][1]);
			Value.ReplaceInline(TEXT("\\n"), TEXT("\n"));
			Out.Add(FName(Rows[Row][0]), FText::FromString(MoveTemp(Value)));
		}
	}

	void EnsureLoaded()
	{
		check(IsInGameThread());
		if (GTables.bLoaded) { return; }
		GTables.bLoaded = true;
		LoadTable(TEXT("BS_tr.csv"), GTables.Turkish);
		LoadTable(TEXT("BS_en.csv"), GTables.English);
	}

	const FText* FindString(FName Key)
	{
		EnsureLoaded();
		const FText* Found = GLanguage == TEXT("tr") ? GTables.Turkish.Find(Key) : nullptr;
		return Found ? Found : GTables.English.Find(Key);
	}

	FString ApplyCase(const FString& In, char32_t (*Convert)(char32_t, bool))
	{
		const bool bTurkish = GLanguage == TEXT("tr");
		FString Out = In;
		for (TCHAR& C : Out) { C = static_cast<TCHAR>(Convert(static_cast<char32_t>(C), bTurkish)); }
		return Out;
	}
}

FText BSLoc::Text(FName Key)
{
	if (Key.IsNone()) { return FText::GetEmpty(); }
	if (const FText* Found = FindString(Key)) { return *Found; }
	bool bAlready = false;
	GTables.Reported.Add(Key, &bAlready);
	if (!bAlready) { UE_LOG(LogBlindSpot, Warning, TEXT("Missing string key: %s"), *Key.ToString()); }
	return FText::FromName(Key);
}

FText BSLoc::Format(FName Key, const FFormatOrderedArguments& Args)
{
	return FText::Format(FTextFormat(Text(Key)), Args);
}

bool BSLoc::Has(FName Key) { return !Key.IsNone() && FindString(Key) != nullptr; }

void BSLoc::SetLanguage(const FString& Code)
{
	const FString Wanted = Code.StartsWith(TEXT("tr"), ESearchCase::IgnoreCase) ? TEXT("tr") : TEXT("en");
	if (Wanted == GLanguage) { return; }
	GLanguage = Wanted;
	GLanguageChanged.Broadcast();
}

const FString& BSLoc::GetLanguage() { return GLanguage; }

FString BSLoc::SystemLanguage()
{
	const FCulturePtr Culture = FInternationalization::Get().GetDefaultLanguage();
	return Culture.IsValid() && Culture->GetTwoLetterISOLanguageName() == TEXT("tr") ? TEXT("tr") : TEXT("en");
}

FString BSLoc::ToUpper(const FString& In) { return ApplyCase(In, &BSLogic::ToUpperChar); }
FString BSLoc::ToLower(const FString& In) { return ApplyCase(In, &BSLogic::ToLowerChar); }
FText BSLoc::Upper(FName Key) { return FText::FromString(ToUpper(Text(Key).ToString())); }

void BSLoc::Reload()
{
	GTables = FTables();
	GLanguageChanged.Broadcast();
}

FBSOnLanguageChanged& BSLoc::OnLanguageChanged() { return GLanguageChanged; }

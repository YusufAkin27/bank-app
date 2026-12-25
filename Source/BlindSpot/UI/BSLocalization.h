// All player-facing text: string keys -> BS_tr.csv / BS_en.csv, switchable while the game runs.
#pragma once

#include "CoreMinimal.h"

DECLARE_MULTICAST_DELEGATE(FBSOnLanguageChanged);

namespace BSLoc
{
	/** Text for Key in the active language; English when the translation is missing; the key itself when unknown. */
	BLINDSPOT_API FText Text(FName Key);

	/** Text with {0}, {1}.. replaced. */
	BLINDSPOT_API FText Format(FName Key, const FFormatOrderedArguments& Args);

	BLINDSPOT_API bool Has(FName Key);

	/** "tr" or "en". Broadcasts OnLanguageChanged when it differs. */
	BLINDSPOT_API void SetLanguage(const FString& Code);
	BLINDSPOT_API const FString& GetLanguage();

	/** "tr" on a Turkish system, otherwise "en". */
	BLINDSPOT_API FString SystemLanguage();

	/** Casing that respects dotted and dotless i in Turkish. */
	BLINDSPOT_API FString ToUpper(const FString& In);
	BLINDSPOT_API FString ToLower(const FString& In);
	BLINDSPOT_API FText Upper(FName Key);

	/** Drops the tables; they are read again on the next lookup (editor iteration). */
	BLINDSPOT_API void Reload();

	BLINDSPOT_API FBSOnLanguageChanged& OnLanguageChanged();
}

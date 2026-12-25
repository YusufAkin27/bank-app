#pragma once

#include "Blueprint/UserWidget.h"
#include "CoreMinimal.h"
#include "BSPuzzleScreen.generated.h"

class UBorder;
class UTextBlock;

/** Text on a device in the world: keypad display, radio dial, terminal. */
UCLASS(NotBlueprintable, meta = (DisableNativeTick))
class UBSPuzzleScreen : public UUserWidget
{
	GENERATED_BODY()

public:
	void SetContent(const FText& InText, const FLinearColor& InColor, float InFontSize, bool bInMirrored);
	/** Text only, for writing on a wall. */
	void SetTransparent(bool bInTransparent);

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;

private:
	void Refresh();

	UPROPERTY(Transient) TObjectPtr<UBorder> Back;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> Block;
	FText Text;
	FLinearColor Color = FLinearColor::White;
	float FontSize = 22.f;
	bool bMirrored = false;
	bool bTransparent = false;
};

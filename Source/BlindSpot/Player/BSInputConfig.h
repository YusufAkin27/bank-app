#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "UObject/Object.h"
#include "BSInputConfig.generated.h"

class UInputAction;
class UInputMappingContext;

/** Input action ids. The remappable ones are also the localization keys "Input_<Id>". */
namespace BSInput
{
	inline const FName Move(TEXT("Move"));
	inline const FName Look(TEXT("Look"));
	inline const FName LookStick(TEXT("LookStick"));
	inline const FName Pause(TEXT("Pause"));

	inline const FName MoveForward(TEXT("MoveForward"));
	inline const FName MoveBack(TEXT("MoveBack"));
	inline const FName MoveLeft(TEXT("MoveLeft"));
	inline const FName MoveRight(TEXT("MoveRight"));
	inline const FName Run(TEXT("Run"));
	inline const FName Crouch(TEXT("Crouch"));
	inline const FName Interact(TEXT("Interact"));
	inline const FName Flashlight(TEXT("Flashlight"));
	inline const FName Battery(TEXT("Battery"));
	inline const FName Inventory(TEXT("Inventory"));
	inline const FName Journal(TEXT("Journal"));
	inline const FName Map(TEXT("Map"));
	inline const FName LeanLeft(TEXT("LeanLeft"));
	inline const FName Focus(TEXT("Focus"));
	inline const FName Use(TEXT("Use"));
}

USTRUCT()
struct FBSKeyBinding
{
	GENERATED_BODY()
	UPROPERTY() FName Action;
	UPROPERTY() FName Key;
	UPROPERTY() bool bGamepad = false;
};

DECLARE_MULTICAST_DELEGATE(FBSBindingsChanged);

/**
 * Builds the Enhanced Input objects at runtime and owns the key bindings.
 * Only bindings that differ from the defaults are written to GameUserSettings.ini.
 */
UCLASS(Config = GameUserSettings)
class BLINDSPOT_API UBSInputConfig : public UObject
{
	GENERATED_BODY()
public:
	/** Creates actions and context and applies the saved bindings. Call once after NewObject. */
	void Initialize();

	static const TArray<FName>& RemappableActions();

	/** Invalid key when the action has no binding on that device (movement on a gamepad is the left stick). */
	UFUNCTION(BlueprintPure, Category = "Input") FKey GetKey(FName Action, bool bGamepad) const;

	/** On failure nothing changes and OutConflict names the action that already uses the key, or says why it is refused. */
	UFUNCTION(BlueprintCallable, Category = "Input") bool Rebind(FName Action, FKey Key, bool bGamepad, FText& OutConflict);
	UFUNCTION(BlueprintCallable, Category = "Input") void ResetToDefaults();

	UInputAction* GetAction(FName Action) const;
	UInputMappingContext* GetContext() const { return Context; }

	/** The mapping context content changed; owners must ask Enhanced Input to rebuild. */
	FBSBindingsChanged OnBindingsChanged;

private:
	UInputAction* CreateAction(FName Name, bool bAxis2D, bool bWhenPaused);
	void RebuildContext();
	void StoreBindings();
	FName FindActionUsing(FKey Key, bool bGamepad, FName Except) const;

	UPROPERTY(Transient) TMap<FName, TObjectPtr<UInputAction>> Actions;
	UPROPERTY(Transient) TObjectPtr<UInputMappingContext> Context;
	UPROPERTY(Config) TArray<FBSKeyBinding> CustomBindings;

	TMap<FName, FKey> KeyboardKeys;
	TMap<FName, FKey> GamepadKeys;
};

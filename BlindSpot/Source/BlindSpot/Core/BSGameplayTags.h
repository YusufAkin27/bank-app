#pragma once

#include "NativeGameplayTags.h"

/** Native tags. ABSPlayerCharacter reports the State.Player.* tags through IGameplayTagAssetInterface. */
namespace BSTags
{
	BLINDSPOT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_Player_Running);
	BLINDSPOT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_Player_Crouching);
	BLINDSPOT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_Player_Hidden);
	BLINDSPOT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_Player_Seated);
	BLINDSPOT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_Player_Wading);
	BLINDSPOT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_Player_InDarkness);
	BLINDSPOT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_Player_Injured);
	BLINDSPOT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_Player_InputLocked);
	BLINDSPOT_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_Player_Dead);
}

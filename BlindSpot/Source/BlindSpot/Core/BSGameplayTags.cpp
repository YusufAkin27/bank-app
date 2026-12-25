#include "Core/BSGameplayTags.h"

namespace BSTags
{
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(State_Player_Running, "State.Player.Running", "Player is running.");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(State_Player_Crouching, "State.Player.Crouching", "Player is crouched.");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(State_Player_Hidden, "State.Player.Hidden", "Player is inside a hiding spot.");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(State_Player_Seated, "State.Player.Seated", "Player sits in the car.");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(State_Player_Wading, "State.Player.Wading", "Player walks through water that slows him down.");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(State_Player_InDarkness, "State.Player.InDarkness", "No meaningful light reaches the player.");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(State_Player_Injured, "State.Player.Injured", "Health feedback is visible.");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(State_Player_InputLocked, "State.Player.InputLocked", "At least one system has locked player input.");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(State_Player_Dead, "State.Player.Dead", "Player has died.");
}

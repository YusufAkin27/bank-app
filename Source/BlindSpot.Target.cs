using UnrealBuildTool;

public class BlindSpotTarget : TargetRules
{
	public BlindSpotTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("BlindSpot");
	}
}

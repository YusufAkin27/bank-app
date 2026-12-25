using UnrealBuildTool;

public class BlindSpot : ModuleRules
{
	public BlindSpot(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicIncludePaths.Add(ModuleDirectory);
		PublicDependencyModuleNames.AddRange(new[] {
			"Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "GameplayTags",
			"AIModule", "NavigationSystem", "GameplayTasks", "UMG", "Slate", "SlateCore",
			"PhysicsCore", "Niagara", "DeveloperSettings", "RHI", "RenderCore", "ImageWrapper", "Json", "JsonUtilities", "AudioMixer"
		});
	}
}

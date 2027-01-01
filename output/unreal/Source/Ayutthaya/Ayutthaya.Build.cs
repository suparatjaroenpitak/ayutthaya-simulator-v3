using UnrealBuildTool;

public class Ayutthaya : ModuleRules
{
	public Ayutthaya(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore" });
		PrivateDependencyModuleNames.AddRange(new string[] { "Slate", "SlateCore", "WebBrowser", "ProceduralMeshComponent", "Sockets", "Networking" });
	}
}

using UnrealBuildTool;

public class AyutthayaEditor : ModuleRules
{
	public AyutthayaEditor(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PrivateDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "UnrealEd", "MaterialEditor", "AssetRegistry", "ImageWrapper", "RenderCore", "Slate", "SlateCore", "ToolMenus", "MeshDescription", "StaticMeshDescription", "Ayutthaya" });
	}
}

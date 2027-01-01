using UnrealBuildTool;

public class AyutthayaEditorTarget : TargetRules
{
	public AyutthayaEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V7;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8;
		ExtraModuleNames.AddRange(new string[] { "Ayutthaya", "AyutthayaEditor" });
	}
}

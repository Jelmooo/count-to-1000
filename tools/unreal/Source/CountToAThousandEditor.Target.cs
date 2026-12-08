using UnrealBuildTool;
public class CountToAThousandEditorTarget : TargetRules
{
	public CountToAThousandEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("CountToAThousand");
	}
}

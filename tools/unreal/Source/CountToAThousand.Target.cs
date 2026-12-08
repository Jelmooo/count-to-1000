using UnrealBuildTool;
public class CountToAThousandTarget : TargetRules
{
	public CountToAThousandTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("CountToAThousand");
	}
}

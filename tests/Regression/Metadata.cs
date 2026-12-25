using EFT;
using Mono.Cecil;
using SAIN.Preset.Shared.Models.Preset.Personalities;
using SAIN.Preset.Shared.Personalities.BasePersonality;

internal static class Metadata
{
    internal static void Check(string pluginPath, string sainDirectory, string game, Action<bool, string> check)
    {
        string interop = Path.Combine(game, "BepInEx", "interop");
        using var resolver = new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(sainDirectory);
        resolver.AddSearchDirectory(Path.Combine(game, "BepInEx", "core"));
        resolver.AddSearchDirectory(interop);
        resolver.AddSearchDirectory(Path.GetDirectoryName(typeof(object).Assembly.Location)!);
        using var plugin = AssemblyDefinition.ReadAssembly(pluginPath, new ReaderParameters { AssemblyResolver = resolver });
        using var sain = AssemblyDefinition.ReadAssembly(Path.Combine(sainDirectory, "SAIN.dll"), new ReaderParameters { AssemblyResolver = resolver });
        var entry = plugin.MainModule.GetType("SAINPersonalityMixer.Plugin");
        var targetFramework = plugin.CustomAttributes.Single(a => a.AttributeType.Name == "TargetFrameworkAttribute");
        check((string)targetFramework.ConstructorArguments[0].Value == ".NETCoreApp,Version=v10.0", "Plugin must target .NET 10");
        var metadata = entry.CustomAttributes.Single(a => a.AttributeType.Name == "BepInPlugin");
        check((string)metadata.ConstructorArguments[0].Value == "com.chazut.sainpersonalitymixer", "Plugin ID changed");
        check((string)metadata.ConstructorArguments[2].Value == "1.0.0", "BepInEx plugin version changed");
        check(plugin.Name.Version.ToString() == "1.0.0.0", "Plugin assembly version changed");
        check(entry.IsPublic && entry.BaseType.FullName == "BepInEx.Unity.IL2CPP.BasePlugin" &&
            entry.BaseType.Scope.Name == "BepInEx.Unity.IL2CPP", "Plugin must use the IL2CPP loader");
        var loader = entry.BaseType.Resolve();
        foreach (var (name, returnType) in new[] { ("Load", "System.Void"), ("Unload", "System.Boolean") })
        {
            var lifecycle = entry.Methods.Single(m => m.Name == name && m.Parameters.Count == 0);
            check(lifecycle.IsPublic && lifecycle.IsVirtual && !lifecycle.IsNewSlot && lifecycle.HasBody &&
                lifecycle.ReturnType.FullName == returnType, $"Invalid IL2CPP {name} override");
            check(loader.Methods.Any(m => m.Name == name && m.IsPublic && m.IsVirtual &&
                m.Parameters.Count == 0 && m.ReturnType.FullName == returnType), $"Installed IL2CPP loader lacks {name}");
        }

        var dependency = entry.CustomAttributes.Single(a => a.AttributeType.Name == "BepInDependency");
        check(dependency.ConstructorArguments.Count == 2 &&
            (string)dependency.ConstructorArguments[0].Value == "me.sol.sain" &&
            dependency.ConstructorArguments[1].Type.FullName == "System.String" &&
            (string)dependency.ConstructorArguments[1].Value == "4.5.1", "SAIN 4.5.1 hard dependency missing");

        var target = sain.MainModule.GetType("SAIN.Models.Preset.Personalities.PersonalityDictionary").Methods.Single(m => m.Name == "GetPersonality");
        var prefix = entry.Methods.Single(m => m.Name == "Prefix");
        check(target.IsPublic && !target.IsStatic && target.Parameters.Count == 2 &&
            target.Parameters[0].ParameterType.FullName == "SAIN.SAINComponent.Classes.Info.SAINBotInfoClass" &&
            target.Parameters[1].IsOut &&
            target.Parameters[1].ParameterType.FullName == typeof(PersonalitySettingsClass).FullName + "&" &&
            target.ReturnType.FullName == typeof(EPersonality).FullName, "SAIN target shape changed");
        check(prefix.IsStatic && prefix.ReturnType.FullName == "System.Boolean" &&
            prefix.Parameters.Select(p => p.Name).SequenceEqual(new[] { "__instance", "__0", "__1", "__result" }),
            "Harmony prefix shape changed");
        check(prefix.Parameters[0].ParameterType.FullName == target.DeclaringType.FullName, "Harmony instance signature");
        check(prefix.Parameters[1].ParameterType.FullName == target.Parameters[0].ParameterType.FullName, "Harmony first argument signature");
        check(prefix.Parameters[2].ParameterType.FullName == target.Parameters[1].ParameterType.FullName, "Harmony out argument signature");
        check(prefix.Parameters[3].ParameterType.FullName == target.ReturnType.FullName + "&", "Harmony result signature");
        foreach (var member in plugin.MainModule.GetMemberReferences())
        {
            string scope = member.DeclaringType.GetElementType().Scope.Name;
            if (scope is "SAIN" or "SAIN.Preset.Shared" or "Assembly-CSharp" or "0Harmony" ||
                scope.StartsWith("BepInEx.", StringComparison.Ordinal) ||
                scope.StartsWith("UnityEngine.", StringComparison.Ordinal))
                check(Resolves(member), "Unresolved plugin API: " + member.FullName);
        }
        foreach (var member in sain.MainModule.GetMemberReferences().Where(m => m.DeclaringType.GetElementType().Scope.Name == "SAIN.Preset.Shared"))
        {
            check(Resolves(member), "SAIN cannot use the selected Shared assembly: " + member.FullName);
        }
        using var gameAssembly = AssemblyDefinition.ReadAssembly(Path.Combine(interop, "Assembly-CSharp.dll"));
        var roles = gameAssembly.MainModule.GetType("EFT.WildSpawnType");
        foreach (var role in Enum.GetValues<WildSpawnType>())
            check((int)roles.Fields.Single(f => f.Name == role.ToString()).Constant == (int)role,
                $"{role} boundary role differs from generated EFT assembly");
        Console.WriteLine("Binary API validation passed: " + sainDirectory);
    }

    private static bool Resolves(MemberReference member) => member switch
    {
        MethodReference method => method.Resolve() != null,
        FieldReference field => field.Resolve() != null,
        _ => true
    };
}

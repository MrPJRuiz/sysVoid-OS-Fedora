// QA only. Compile with mcs -r:/usr/lib/mono/Mono.Cecil/Mono.Cecil.dll SpaceshipFix.cs
// Run mono SpaceshipFix.exe /path/to/Spaceship_Data/Managed on a fresh test copy.
// Only the Unity Spaceship 2021.2.0 Windows x64 benchmark is supported.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using Mono.Cecil;
using Mono.Cecil.Cil;

class SpaceshipFix
{
    static ModuleDefinition Read(string path, string expected)
    {
        var bytes = File.ReadAllBytes(path);
        using (var hash = SHA256.Create())
            if (BitConverter.ToString(hash.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant() != expected)
                throw new InvalidDataException("Expected the original benchmark file: " + path);
        return ModuleDefinition.ReadModule(new MemoryStream(bytes));
    }

    static void Main(string[] args)
    {
        if (args.Length != 1) throw new ArgumentException("Pass the Spaceship_Data/Managed directory");
        Directory.SetCurrentDirectory(args[0]);
        const string timeline = "Unity.Timeline.dll", rigs = "GameplayIngredients.dll";
        var t = Read(timeline, "740bcb33388998722f4d754d4ff94e2d9b1a688310607f65c843105cf7055956");
        var r = Read(rigs, "8fee589f307e3a31a87b0eee2d213ff1133a0acf7cf2f85e795c9d2748cf8e05");

        // Evaluate can tear down the director during a transition. Check the
        // reloaded graph before synchronizing, preserving the normal sync reset.
        var frame = t.GetType("UnityEngine.Timeline.DirectorControlPlayable")
            .Methods.Single(m => m.Name == "ProcessFrame").Body;
        var at = frame.Instructions.ToDictionary(i => i.Offset);
        var il = frame.GetILProcessor();
        il.InsertBefore(at[0x7b], il.Create(OpCodes.Ldloca_S, frame.Variables[0]));
        il.InsertBefore(at[0x7b], il.Create(OpCodes.Call, (MethodReference)at[0x55].Operand));
        il.InsertBefore(at[0x7b], il.Create(OpCodes.Brfalse, at[0x95]));

        // A rig can unregister itself or register another rig in UpdateRig.
        // Enumerate the current group's snapshot so changes apply next frame.
        var update = r.GetType("GameplayIngredients.Rigs.RigManager")
            .Methods.Single(m => m.Name == "UpdateRigDictionary").Body;
        var iter = update.Instructions.Single(i => i.Offset == 0x49);
        var list = (GenericInstanceType)((MethodReference)iter.Operand).DeclaringType;
        var copy = r.ImportReference(typeof(Enumerable).GetMethods()
            .Single(m => m.Name == "ToList" && m.GetParameters().Length == 1));
        var snapshot = new GenericInstanceMethod(copy);
        snapshot.GenericArguments.Add(list.GenericArguments[0]);
        var loop = update.GetILProcessor();
        loop.InsertBefore(iter, loop.Create(OpCodes.Call, snapshot));
        t.Write(timeline + ".new");
        r.Write(rigs + ".new");
        foreach (var name in new[] { timeline, rigs })
            File.Replace(name + ".new", name, name + ".original");
    }
}

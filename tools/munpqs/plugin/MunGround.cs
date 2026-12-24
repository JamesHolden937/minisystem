// The Mun's ground in the game: a PQSMod that asks munGround.dll (tools/munpqs/plugin/munGround.cpp, the same code as the offline viewer) for height and colour.
// Kopernicus reads it from a MunGround node in PQS/Mods; BurstPQS calls it once per terrain quad on its worker threads; everything else in the game (surface height
// under a vessel, map baking) asks one point at a time. Build: tools/munpqs/plugin/build.sh. Windows only, which includes Proton.
using System;
using System.IO;
using System.Runtime.InteropServices;
using BurstPQS;
using Kopernicus.ConfigParser.Attributes;
using Kopernicus.ConfigParser.Enumerations;
using Kopernicus.Configuration.ModLoader;
using Unity.Collections;
using Unity.Collections.LowLevel.Unsafe;
using UnityEngine;

[assembly: KSPAssembly("MiniSystemMunGround", 1, 0)]
[assembly: KSPAssemblyDependency("BurstPQS", 1, 0)]
[assembly: KSPAssemblyDependency("Kopernicus", 1, 0)]

namespace MiniSystem
{
    static unsafe class Native
    {
        [DllImport("kernel32", CharSet = CharSet.Unicode, SetLastError = true)] static extern IntPtr LoadLibraryW(string path);
        [DllImport("kernel32", CharSet = CharSet.Ansi, SetLastError = true)] static extern IntPtr GetProcAddress(IntPtr library, string name);
        [UnmanagedFunctionPointer(CallingConvention.Winapi)] delegate int OpenFn(void* file, ulong size);
        [UnmanagedFunctionPointer(CallingConvention.Winapi)] public delegate void GroundFn(double* dir, int count, double* height, float* rgba);
        public static GroundFn Ground;          // null = not loaded: the Mun is then a smooth ball, and the log says why
        public static float Low, High;
        static bool tried;

        public static void Load(string folder)
        {
            if (tried) return; tried = true;
            try
            {
                string dir = Path.Combine(KSPUtil.ApplicationRootPath, "GameData", folder);
                IntPtr lib = LoadLibraryW(Path.GetFullPath(Path.Combine(dir, "munGround.dll")));
                if (lib == IntPtr.Zero) throw new Exception("munGround.dll did not load, Windows error " + Marshal.GetLastWin32Error());
                byte[] file = File.ReadAllBytes(Path.Combine(dir, "ground.bin"));
                IntPtr memory = Marshal.AllocHGlobal(file.Length); Marshal.Copy(file, 0, memory, file.Length);      // kept for as long as the game runs
                var open = Marshal.GetDelegateForFunctionPointer<OpenFn>(GetProcAddress(lib, "munOpen"));
                if (open((void*)memory, (ulong)file.Length) != 1) throw new Exception("ground.bin is damaged");
                Low = ((float*)memory)[2]; High = ((float*)memory)[3];
                Ground = Marshal.GetDelegateForFunctionPointer<GroundFn>(GetProcAddress(lib, "munGround"));
                Debug.Log($"[MiniSystem] Mun ground loaded: {file.Length >> 20} MB, map heights {Low:F0} to {High:F0} m");
            }
            catch (Exception e) { Debug.LogError("[MiniSystem] Mun ground NOT loaded: " + e); }
        }
    }

    public unsafe class PQSMod_MunGround : PQSMod
    {
        public string folder = "MiniSystem/PluginData/Mun";
        public override void OnSetup() { requirements = PQS.ModiferRequirements.MeshColorChannel; Native.Load(folder); }
        public override double GetVertexMaxHeight() { Native.Load(folder); return Native.High + 400; }      // the fine layer adds less than that
        public override double GetVertexMinHeight() { Native.Load(folder); return Native.Low - 400; }

        public override void OnVertexBuildHeight(PQS.VertexBuildData data)
        {
            if (Native.Ground == null) return;
            Vector3d d = data.directionFromCenter; double h = 0; Native.Ground((double*)&d, 1, &h, null); data.vertHeight += h;
        }
        public override void OnVertexBuild(PQS.VertexBuildData data)
        {
            if (Native.Ground == null) return;
            Vector3d d = data.directionFromCenter; double h = 0; Color c; Native.Ground((double*)&d, 1, &h, (float*)&c); data.vertColor = c;
        }
    }

    [RequireConfigType(ConfigType.Node)]
    public class MunGround : ModLoader<PQSMod_MunGround>
    {
        [ParserTarget("folder")] public string Folder { get { return Mod.folder; } set { Mod.folder = value; } }
    }

    [BatchPQSMod(typeof(PQSMod_MunGround))]
    public unsafe class BatchMunGround : BatchPQSMod<PQSMod_MunGround>
    {
        public BatchMunGround(PQSMod_MunGround mod) : base(mod) { }
        public override void OnQuadPreBuild(PQ quad, BatchPQSJobSet jobSet) { base.OnQuadPreBuild(quad, jobSet); if (Native.Ground != null) jobSet.Add(new Job()); }

        struct Job : IBatchPQSHeightJob, IBatchPQSVertexJob
        {
            Color* colour;
            public void BuildHeights(in BuildHeightsData data)
            {
                int n = data.VertexCount; colour = (Color*)UnsafeUtility.Malloc(n * sizeof(Color), 16, Allocator.Temp);
                Native.Ground((double*)data.directionFromCenter.GetDataPtr(), n, data.vertHeight.GetDataPtr(), (float*)colour);
            }
            public void BuildVertices(in BuildVerticesData data) { UnsafeUtility.MemCpy(data.vertColor.GetDataPtr(), colour, data.VertexCount * sizeof(Color)); }
        }
    }
}

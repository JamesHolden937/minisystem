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
using UnityEngine.Rendering;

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
        public static float Low, High, Mean;    // map heights, metres above the sphere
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
                int w = ((int*)memory)[0], h = ((int*)memory)[1]; ushort* map = (ushort*)((byte*)memory + 16); double sum = 0, area = 0;
                for (int y = 4; y < h; y += 8) { double a = Math.Sin(Math.PI * (y + 0.5) / h); for (int x = 4; x < w; x += 8) { sum += a * map[(long)y * w + x]; area += a; } }
                Mean = Low + (High - Low) * (float)(sum / area / 65535);
                Ground = Marshal.GetDelegateForFunctionPointer<GroundFn>(GetProcAddress(lib, "munGround"));
                Debug.Log($"[MiniSystem] Mun ground loaded: {file.Length >> 20} MB, map heights {Low:F0} to {High:F0} m, mean {Mean:F0}");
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

    // The Mun's own shadow on its night side (night/NightShadow.shader), multiplied into the Sun's shadow mask before the ground is lit.
    [KSPAddon(KSPAddon.Startup.Flight, false)]
    public class NightShadow : MonoBehaviour
    {
        static Material material; static bool tried;
        CommandBuffer draw; Light sun; CelestialBody body;

        void Start()
        {
            if (!tried)
            {
                tried = true; string file = Path.Combine(KSPUtil.ApplicationRootPath, "GameData", "MiniSystem/PluginData/Mun/night.bundle"); var bundle = AssetBundle.LoadFromFile(Path.GetFullPath(file));
                Shader shader = bundle == null ? null : bundle.LoadAllAssets<Shader>()[0]; if (bundle != null) bundle.Unload(false);
                if (shader != null && shader.isSupported) material = new Material(shader); else Debug.LogError("[MiniSystem] night shadow NOT loaded: slopes on the Mun's night side may glitter");
            }
            if (material == null) { enabled = false; return; }
            var quad = new Mesh { vertices = new[] { new Vector3(-1, -1, 0), new Vector3(-1, 3, 0), new Vector3(3, -1, 0) }, triangles = new[] { 0, 1, 2 } };
            draw = new CommandBuffer { name = "MiniSystem night shadow" }; draw.DrawMesh(quad, Matrix4x4.identity, material, 0, 0); Camera.onPreCull += Aim;
        }
        void Update()
        {
            CelestialBody now = FlightGlobals.currentMainBody; if (now == body) return;
            Stop(); body = now; if (body == null || body.pqsController == null || body.pqsController.GetComponentInChildren<PQSMod_MunGround>(true) == null || Native.Ground == null) return;
            sun = Sun.Instance.GetComponent<Light>(); sun.AddCommandBuffer(LightEvent.AfterScreenspaceMask, draw); Debug.Log("[MiniSystem] night shadow on at " + body.bodyName);
        }
        void Aim(Camera camera)
        {
            if (sun == null) return;
            Vector3 centre = body.position, light = -sun.transform.forward;
            material.SetVector("_Body", new Vector4(centre.x, centre.y, centre.z, (float)body.Radius + Native.Mean)); material.SetVector("_Sun", new Vector4(light.x, light.y, light.z, 0.012f));
            material.SetMatrix("_ToWorld", (GL.GetGPUProjectionMatrix(camera.projectionMatrix, false) * camera.worldToCameraMatrix).inverse);
        }
        void Stop() { if (sun != null) sun.RemoveCommandBuffer(LightEvent.AfterScreenspaceMask, draw); sun = null; }
        void OnDestroy() { Camera.onPreCull -= Aim; Stop(); }
    }
}

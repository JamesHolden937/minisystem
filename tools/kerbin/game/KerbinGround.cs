// Our own Kerbin in the game: a PQSMod that asks kerbinGround.dll (kerbinGround.cpp, the same code as the offline tool) for height, colour and what grows, and the canopy: woods beyond
// the trees' range as one raised skin over the treetops. Kopernicus reads it from a KerbinGround node in PQS/Mods; BurstPQS calls it once per terrain quad on its worker threads;
// everything else in the game asks one point at a time. The trees themselves are Parallax's: KerbinTrees.cs. Build: build.sh. Windows only, which includes Proton.
using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using BurstPQS;
using Kopernicus.ConfigParser.Attributes;
using Kopernicus.ConfigParser.Enumerations;
using Kopernicus.Configuration.ModLoader;
using Unity.Collections;
using Unity.Collections.LowLevel.Unsafe;
using UnityEngine;

[assembly: KSPAssembly("MiniSystemKerbinGround", 1, 0)]
[assembly: KSPAssemblyDependency("BurstPQS", 1, 0)]
[assembly: KSPAssemblyDependency("Kopernicus", 1, 0)]

namespace MiniSystem
{
    public static unsafe class KerbinNative
    {
        [DllImport("kernel32", CharSet = CharSet.Unicode, SetLastError = true)] static extern IntPtr LoadLibraryW(string path);
        [DllImport("kernel32", CharSet = CharSet.Ansi, SetLastError = true)] static extern IntPtr GetProcAddress(IntPtr library, string name);
        [DllImport("kernel32", CharSet = CharSet.Unicode, SetLastError = true)] static extern IntPtr CreateFileW(string path, uint access, uint share, IntPtr security, uint mode, uint flags, IntPtr template);
        [DllImport("kernel32", CharSet = CharSet.Unicode, SetLastError = true)] static extern IntPtr CreateFileMappingW(IntPtr file, IntPtr security, uint protect, uint high, uint low, string name);
        [DllImport("kernel32", SetLastError = true)] static extern IntPtr MapViewOfFile(IntPtr mapping, uint access, uint high, uint low, UIntPtr size);
        [UnmanagedFunctionPointer(CallingConvention.Winapi)] delegate int OpenFn(void* file, ulong size);
        [UnmanagedFunctionPointer(CallingConvention.Winapi)] public delegate void GroundFn(double* dir, int count, float far, double* height, float* rgba, float* plant);
        [UnmanagedFunctionPointer(CallingConvention.Winapi)] public delegate void WoodsFn(double* dir, int step, int share, float* woods);
        [UnmanagedFunctionPointer(CallingConvention.Winapi)] public delegate int IceFn(double* dir, int count, float* ice);
        [UnmanagedFunctionPointer(CallingConvention.Winapi)] public delegate void TintFn(float strength);
        public static TintFn Tint;             // for tools/farm (KerbinTrees.cs: Retint)
        public static IceFn Ice;
        public static WoodsFn Woods;
        public static GroundFn Ground;          // null = not loaded: Kerbin is then a smooth ball, and the log says why
        static bool tried;

        public static void Load(string folder)
        {
            if (tried) return; tried = true;
            try
            {
                string dir = Path.Combine(KSPUtil.ApplicationRootPath, "GameData", folder), map = Path.GetFullPath(Path.Combine(dir, "ground.bin"));
                IntPtr lib = LoadLibraryW(Path.GetFullPath(Path.Combine(dir, "kerbinGround.dll")));
                if (lib == IntPtr.Zero) throw new Exception("kerbinGround.dll did not load, Windows error " + Marshal.GetLastWin32Error());
                long size = new FileInfo(map).Length;                    // 670 MB: mapped, not read, so that only the parts in use take memory
                IntPtr file = CreateFileW(map, 0x80000000, 1, IntPtr.Zero, 3, 0x10000000, IntPtr.Zero), view = IntPtr.Zero;
                if (file != new IntPtr(-1)) { IntPtr mapping = CreateFileMappingW(file, IntPtr.Zero, 2, 0, 0, null); if (mapping != IntPtr.Zero) view = MapViewOfFile(mapping, 4, 0, 0, UIntPtr.Zero); }
                if (view == IntPtr.Zero) throw new Exception("ground.bin cannot be mapped, Windows error " + Marshal.GetLastWin32Error());
                if (Marshal.GetDelegateForFunctionPointer<OpenFn>(GetProcAddress(lib, "kerbinOpen"))((void*)view, (ulong)size) != 1) throw new Exception("ground.bin is damaged");
                Woods = Marshal.GetDelegateForFunctionPointer<WoodsFn>(GetProcAddress(lib, "kerbinWoods"));
                Tint = Marshal.GetDelegateForFunctionPointer<TintFn>(GetProcAddress(lib, "kerbinTint"));
                Ice = Marshal.GetDelegateForFunctionPointer<IceFn>(GetProcAddress(lib, "kerbinIce"));
                Ground = Marshal.GetDelegateForFunctionPointer<GroundFn>(GetProcAddress(lib, "kerbinGround"));
                Debug.Log($"[MiniSystem] Kerbin ground loaded: {size >> 20} MB mapped");
            }
            catch (Exception e) { Debug.LogError("[MiniSystem] Kerbin ground NOT loaded: " + e); }
        }
    }

    /// What grows at each of a quad's 225 vertices, written by the worker threads while the quad is built. Memory is kept and used again, never given back.
    public static unsafe class KerbinPlants
    {
        public const int Side = 15, Count = Side * Side;
        public static readonly int Values = 15;      // kerbinMap.h: Plant. Not const: other DLLs (../../ground) would keep the old number till rebuilt
        public const int Oak = 0, Pine = 1, Palm = 2, Baobab = 3, Green = 4, Cover = 5, Leaf = 6, Conifer = 9, Dense = 10, Berg = 11, Shade = 12;
        static readonly Dictionary<PQ, IntPtr> used = new Dictionary<PQ, IntPtr>(); static readonly Stack<IntPtr> free = new Stack<IntPtr>();
        public static float* Of(PQ quad) { return used.TryGetValue(quad, out IntPtr p) ? (float*)p : null; }
        internal static float* Take(PQ quad)
        {
            if (!used.TryGetValue(quad, out IntPtr p)) { p = free.Count > 0 ? free.Pop() : Marshal.AllocHGlobal(Count * Values * sizeof(float)); used[quad] = p; }
            UnsafeUtility.MemClear((void*)p, Count * Values * sizeof(float)); return (float*)p;
        }
        internal static void Give(PQ quad) { if (used.TryGetValue(quad, out IntPtr p)) { used.Remove(quad); free.Push(p); } if (fine.TryGetValue(quad, out p)) { fine.Remove(quad); spare.Push(p); } }

        /// Trees stand by a mask with patches of 95 m, which the vertices of coarser quads (76 and 153 m apart) cannot hold: those two levels get it at the finest quads' own points, or their canopy showed woods where no trees are found later.
        /// Still coarser quads, 6 km to some 700 km away, get the density alone, four times as fine as their own points
        public const int Finest = 12, Most = 4;                            // config.py: LEVEL; points between two vertices, at most
        static readonly Dictionary<PQ, IntPtr> fine = new Dictionary<PQ, IntPtr>(); static readonly Stack<IntPtr> spare = new Stack<IntPtr>();
        public static int Step(PQ quad) { int k = Finest - quad.subdivision; return k <= 0 ? 0 : k == 1 ? 2 : Most; }
        public static bool Share(PQ quad) { return Finest - quad.subdivision > 2; }
        public static float* Woods(PQ quad) { return fine.TryGetValue(quad, out IntPtr p) ? (float*)p : null; }       // oak and pine, less .5, or density and share of needle trees; the first is NaN where there is no wood
        internal static float* TakeWoods(PQ quad)
        {
            if (Step(quad) == 0) return null; int side = 14 * Most + 1;
            if (!fine.TryGetValue(quad, out IntPtr p)) { p = spare.Count > 0 ? spare.Pop() : Marshal.AllocHGlobal(side * side * 2 * sizeof(float)); fine[quad] = p; }
            *(float*)p = float.NaN; return (float*)p;
        }
    }

    public unsafe class PQSMod_KerbinGround : PQSMod
    {
        public string folder = "MiniSystem/PluginData/Kerbin";
        /// The offline viewer's colours are too bright under the game's light: our grass came out at .95 where TPR's is .61 (same place, same hour)
        /// The game has no tone mapping: under a bright cloud the ground gets about twice its own colour, and all above .5 turns white. So sand is held back, grass is not. Snow (bluish white) may turn white; from 2.5 to 3.5 km
        /// Parallax goes over to a texture of dark rubble and few clouds stand above, so up there snow is brighter than 1, or it looks like bare rock
        public static Color Shown(Color c, double height)
        {
            float m = Mathf.Max(c.r, Mathf.Max(c.g, c.b)), l = m * Light, k = Light * (l > .46f ? (.46f + (l - .46f) * .33f) / l : 1), snow = Mathf.Clamp01((c.b - c.r) * 40) * Mathf.Clamp01((m - .6f) * 5);
            k += (SnowLow + (SnowHigh - SnowLow) * Mathf.Clamp01((float)(height - 2500) / 1000) - k) * snow; return new Color(c.r * k, c.g * k, c.b * k, 1);
        }
        public const float SnowLow = .85f, SnowHigh = 1.6f;
        public const float Light = .92f, LeafLight = .86f;
        public const int Painted = 5;           // quads coarser than this lie behind the horizon while there is terrain at all (config.py: FADE), and their woods are paint; finer ones carry trees or canopy
        public override void OnSetup() { requirements = PQS.ModiferRequirements.MeshColorChannel; KerbinNative.Load(folder); }
        public override double GetVertexMaxHeight() { return 7500; }
        public override double GetVertexMinHeight() { return -5000; }
        public override void OnVertexBuildHeight(PQS.VertexBuildData data)
        {
            if (KerbinNative.Ground == null) return;
            Vector3d d = data.directionFromCenter; double h = 0; KerbinNative.Ground((double*)&d, 1, 0, &h, null, null); data.vertHeight += h;
        }
        public override void OnVertexBuild(PQS.VertexBuildData data)
        {
            if (KerbinNative.Ground == null) return;
            Vector3d d = data.directionFromCenter; double h = 0; Color c; KerbinNative.Ground((double*)&d, 1, 0, &h, (float*)&c, null); data.vertColor = Shown(c, h);
        }
        public override void OnQuadBuilt(PQ quad) { if (quad.subdivision >= Painted) Canopy.Built(quad); IceSheets.Built(quad); }
        public override void OnQuadDestroy(PQ quad) { Canopy.Gone(quad); KerbinPlants.Give(quad); IceSheets.Gone(quad); IceSheets.Give(quad); }
    }

    [RequireConfigType(ConfigType.Node)]
    public class KerbinGround : ModLoader<PQSMod_KerbinGround>
    {
        [ParserTarget("folder")] public string Folder { get { return Mod.folder; } set { Mod.folder = value; } }
    }

    [BatchPQSMod(typeof(PQSMod_KerbinGround))]
    public unsafe class BatchKerbinGround : BatchPQSMod<PQSMod_KerbinGround>
    {
        public BatchKerbinGround(PQSMod_KerbinGround mod) : base(mod) { }
        public override void OnQuadPreBuild(PQ quad, BatchPQSJobSet jobSet)
        {
            base.OnQuadPreBuild(quad, jobSet);
            if (KerbinNative.Ground != null) jobSet.Add(new Job { radius = mod.sphere.radius, far = quad.subdivision < PQSMod_KerbinGround.Painted ? 1 : 0, plant = quad.subdivision < PQSMod_KerbinGround.Painted ? null : KerbinPlants.Take(quad), woods = quad.subdivision < PQSMod_KerbinGround.Painted ? null : KerbinPlants.TakeWoods(quad), step = KerbinPlants.Step(quad), share = KerbinPlants.Share(quad) ? 1 : 0, ice = IceSheets.Take(quad) });
        }

        struct Job : IBatchPQSHeightJob, IBatchPQSVertexJob
        {
            public float far; public double radius; public int step, share; [NativeDisableUnsafePtrRestriction] public float* ice; [NativeDisableUnsafePtrRestriction] public float* woods; [NativeDisableUnsafePtrRestriction] public float* plant; [NativeDisableUnsafePtrRestriction] Color* colour;
            public void BuildHeights(in BuildHeightsData data)
            {
                int n = data.VertexCount; colour = (Color*)UnsafeUtility.Malloc(n * sizeof(Color), 16, Allocator.Temp);
                KerbinNative.Ground((double*)data.directionFromCenter.GetDataPtr(), n, far, data.vertHeight.GetDataPtr(), (float*)colour, n == KerbinPlants.Count ? plant : null); double* h = data.vertHeight.GetDataPtr(); for (int i = 0; i < n; i++) colour[i] = PQSMod_KerbinGround.Shown(colour[i], h[i] - radius);
                if (ice != null && n == KerbinPlants.Count) { bool cold = false; double* d = (double*)data.directionFromCenter.GetDataPtr(); for (int i = 0; i < n; i += n - 1) cold |= Math.Abs(d[3 * i + 1]) > .8; if (cold && KerbinNative.Ice(d, n, ice) == 0) ice[0] = float.NaN; }
                if (woods == null || plant == null || n != KerbinPlants.Count) return; bool any = false; for (int i = 0; i < n; i++) any |= plant[i * KerbinPlants.Values + KerbinPlants.Dense] > 0;
                if (any) KerbinNative.Woods((double*)data.directionFromCenter.GetDataPtr(), step, share, woods);
            }
            public void BuildVertices(in BuildVerticesData data) { Color* o = (Color*)data.vertColor.GetDataPtr(); for (int i = 0; i < data.VertexCount; i++) o[i] = colour[i]; }
        }
    }

    /// The woods beyond the trees: over every terrain quad with closed wood layers between the wood's floor and its treetops (canopy/CanopyMesh.cs), cut to the shape of the crowns by canopy/Canopy.shader, which fades them in where the trees end.
    [KSPAddon(KSPAddon.Startup.MainMenu, true)]
    public unsafe class Canopy : MonoBehaviour
    {
        const float Near = 2200, Far = 2750;        // metres from the camera over which it appears: complete before the trees thin out, 2640 to 3300 (config.py: RANGE)
        const int PerFrame = 12;
        class Sheet { public PQ quad; public GameObject thing; public MeshRenderer renderer; public Mesh mesh; public Texture2D woods; public float size; public bool on, close; public int trees; }
        static readonly Dictionary<PQ, Sheet> sheets = new Dictionary<PQ, Sheet>(); static readonly List<Sheet> all = new List<Sheet>(); static Material material, whole;      // whole: does not give way near the camera
        static readonly int radius = Shader.PropertyToID("_PlanetRadius"), woods = Shader.PropertyToID("_Woods");
        /// Do single trees stand on this quad? Set by KerbinTrees.cs. Parallax plants only the finest quads, and above 500 m/s BurstPQS makes no new ones: there the canopy has to stay, however near
        public static Func<PQ, bool> Trees;
        const int Overlap = 10;                     // frames the canopy stays after the trees were ordered: the graphics card answers a little later
        public static bool Covers(PQ quad) { return sheets.TryGetValue(quad, out Sheet s) && s.on && s.close; }
        public static bool Show = true; public static int Drawn;
        static readonly List<Vector3> verts = new List<Vector3>(); static readonly List<Vector3> normals = new List<Vector3>();
        static readonly Vector2[] uv = new Vector2[KerbinPlants.Count]; static readonly Vector3[] ups = new Vector3[KerbinPlants.Count]; static readonly float[] flip = new float[KerbinPlants.Count];

        /// Two faults of the shader that draws our map from orbit, both out of reach of Parallax's configs. It shone all over, a grey veil in which woods and grass were alike. And it adds the picture of the ore scan to every
        /// pixel but does not declare it: without a scan it gets Unity's stand-in, grey, and the night side glowed. Again and again, because Parallax makes the material anew when it loads the map again, and the game takes its scan away when it is switched off
        /// The title screen shows a copy of the planet with a material of its own, made when that scene loads: it needs the same. It is also drawn by
        /// the shader's forward pass, where the sea's highlight that suits the game (power .5) is a pale sheet over all water, by night too: there it gets a round one
        const string Baked = "Custom/ParallaxScaledBaked"; static Texture2D noScan;
        void Matt()
        {
            CelestialBody b = FlightGlobals.fetch == null ? null : FlightGlobals.Bodies.Find(x => x.bodyName == "Kerbin"); if (b == null) return; if (b.scaledBody != null) Matt(b.scaledBody.GetComponent<Renderer>(), b.ResourceMap == null);
            if (HighLogic.LoadedScene != GameScenes.MAINMENU) return; MainMenu menu = FindObjectOfType<MainMenu>(); if (menu == null || menu.envLogic == null || menu.envLogic.areas == null) return;
            foreach (GameObject a in menu.envLogic.areas) if (a != null) foreach (Transform t in a.transform) if (t.name == "Kerbin") { Renderer r = t.GetComponent<Renderer>(); Matt(r, true); if (r != null && r.sharedMaterial != null && r.sharedMaterial.shader.name == Baked) { r.sharedMaterial.SetFloat("_OceanSpecularPower", 30); r.sharedMaterial.SetFloat("_OceanSpecularIntensity", .5f); } }
        }
        static void Matt(Renderer r, bool clear)
        {
            Material m = r == null ? null : r.sharedMaterial; if (m == null || m.shader.name != Baked) return; if (m.GetFloat("_SpecularIntensity") != 0) m.SetFloat("_SpecularIntensity", 0);
            if (noScan == null) { noScan = new Texture2D(1, 1, TextureFormat.RGBA32, false) { name = "no ore scan" }; noScan.SetPixel(0, 0, Color.clear); noScan.Apply(); }
            if (clear) m.SetTexture("_ResourceMap", noScan);
        }

        void Start()
        {
            DontDestroyOnLoad(this); InvokeRepeating("Matt", .2f, .2f);
            string dir = Path.Combine(KSPUtil.ApplicationRootPath, "GameData", "MiniSystem/PluginData/Kerbin"), file = Path.GetFullPath(Path.Combine(dir, "canopy.bundle"));
            var bundle = File.Exists(file) ? AssetBundle.LoadFromFile(file) : null; Shader shader = null; if (bundle != null) { foreach (var x in bundle.LoadAllAssets<Shader>()) if (x.name == "MiniSystem/Ice") IceSheets.Material = x.isSupported ? new Material(x) : null; else shader = x; bundle.Unload(false); }
            if (IceSheets.Material == null) Debug.LogError("[MiniSystem] ice shader NOT loaded: open sea at the poles");
            if (shader == null || !shader.isSupported) { Debug.LogError("[MiniSystem] canopy shader NOT loaded: distant woods are bare ground"); enabled = false; return; }
            material = new Material(shader); foreach (var n in new[] { "broad", "needle", "broadN", "needleN" }) material.SetTexture("_" + char.ToUpper(n[0]) + n.Substring(1), Picture(dir, n + ".png")); material.SetVector("_Range", new Vector4(Near, Far, 0, 0)); whole = new Material(material); whole.SetVector("_Range", new Vector4(-2, -1, 0, 0));
            Debug.Log("[MiniSystem] canopy ready");
        }
        static Texture2D Picture(string dir, string name) { var t = new Texture2D(2, 2, TextureFormat.RGBA32, true, true) { wrapMode = TextureWrapMode.Repeat, anisoLevel = 8 }; t.LoadImage(File.ReadAllBytes(Path.Combine(dir, name)), false); t.Compress(true); t.Apply(true, true); return t; }

        static double Spacing(PQ q) { return Math.PI / 2 * q.sphereRoot.radius / Math.Pow(2, q.subdivision) / 14; }
        static bool Any(float* w, int side, bool share) { if (w == null || float.IsNaN(*w)) return false; if (share) { for (int i = 0; i < 2 * side * side; i += 2) if (w[i] > .04f) return true; } else for (int i = 0; i < 2 * side * side; i++) if (w[i] > 0) return true; return false; }
        /// Once the terrain is switched off, high up, its quads stay as they are and still say that they are visible: the canopy hung there in dark rags over the map from orbit
        internal static bool Seen(PQ q) { return q.isVisible && !q.isForcedInvisible && q.sphereRoot.isActive && !q.sphereRoot.isDisabled; }
        internal static void Built(PQ quad)
        {
            Gone(quad); float* p = KerbinPlants.Of(quad); if (p == null) return;
            if (KerbinPlants.Step(quad) > 0 ? !Any(KerbinPlants.Woods(quad), 14 * KerbinPlants.Step(quad) + 1, KerbinPlants.Share(quad)) : !CanopyMesh.Any(p, Spacing(quad))) return;
            var s = new Sheet { quad = quad, size = (float)(2 * quad.sphereRoot.radius / Math.Pow(2, quad.subdivision)) }; sheets[quad] = s; all.Add(s);
        }
        internal static void Gone(PQ quad)
        {
            if (!sheets.TryGetValue(quad, out Sheet s)) return; sheets.Remove(quad); all.Remove(s);
            if (s.mesh != null) Destroy(s.mesh); if (s.woods != null) Destroy(s.woods); if (s.thing != null) Destroy(s.thing);
        }

        void LateUpdate()
        {
            // Parallax skips this whenever the planet's textures were loaded before it asked for them (EventHandler.RequestLoad); its ground then takes every height for 1500 km: tiles with
            // two textures show the upper one only, with hard edges against their neighbours along every shore
            if (FlightGlobals.fetch != null && FlightGlobals.currentMainBody != null) Shader.SetGlobalFloat(radius, (float)FlightGlobals.currentMainBody.Radius);
            IceSheets.Update(); if (all.Count == 0) { Drawn = 0; return; }
            var camera = FlightCamera.fetch != null && HighLogic.LoadedSceneIsFlight ? FlightCamera.fetch.mainCamera : Camera.main; if (camera == null) return;
            Vector3 eye = camera.transform.position; int made = 0, drawn = 0;
            for (int i = all.Count - 1; i >= 0; i--)
            {
                Sheet s = all[i]; if (s.quad == null) { all.RemoveAt(i); continue; }
                bool on = Show && Seen(s.quad), close = false;
                if (on)
                {
                    float away = (s.quad.transform.position - eye).magnitude;
                    if (away - s.size < Far) { s.trees = Trees != null && Trees(s.quad) ? s.trees + 1 : 0; close = s.trees == 0 || s.close && s.trees < Overlap; }
                    on = close || away + s.size > Near;
                }
                if (on && s.thing == null) { if (made >= PerFrame || s.quad.isQueuedForNormalUpdate) continue; Make(s); made++; }
                if (s.thing != null && close != s.close) { s.close = close; s.renderer.sharedMaterial = close ? whole : material; }
                if (s.thing != null && on != s.on) { s.on = on; s.renderer.enabled = on; }
                if (on) drawn++;
            }
            Drawn = drawn;
        }

        // seen from the middle of the planet the quad lies on one face of a cube; the angle along that face times the radius gives crowns of even size over all of it
        static void Make(Sheet s)
        {
            PQ q = s.quad; float* p = KerbinPlants.Of(q); q.mesh.GetVertices(verts); q.mesh.GetNormals(normals); if (p == null || verts.Count != KerbinPlants.Count || normals.Count != KerbinPlants.Count) return;
            Transform planet = q.sphereRoot.transform, own = q.transform; double R = q.sphereRoot.radius; Vector3d middle = planet.InverseTransformPoint(own.position); int a = 0;
            for (int k = 1; k < 3; k++) if (Math.Abs(middle[k]) > Math.Abs(middle[a])) a = k; int b = (a + 1) % 3, c = (a + 2) % 3; double turn = Math.Sign(middle[a]), U0 = 0, V0 = 0;
            Matrix4x4 to = planet.worldToLocalMatrix * own.localToWorldMatrix; Vector3 along = Vector3.zero; along[b] = 1; along = to.inverse.MultiplyVector(along);
            for (int i = 0; i < KerbinPlants.Count; i++)
            {
                Vector3d d = middle + (Vector3d)to.MultiplyVector(verts[i]); double u = Math.Atan2(d[b], d[a] * turn) * R / CanopyMesh.Tile, v = Math.Atan2(d[c], d[a] * turn) * R / CanopyMesh.Tile; if (i == 0) { U0 = Math.Floor(u / 64) * 64; V0 = Math.Floor(v / 64) * 64; }
                ups[i] = to.inverse.MultiplyVector((Vector3)d.normalized).normalized; uv[i] = new Vector2((float)(u - U0), (float)(v - V0)); Vector3 n = normals[i], t = along - n * Vector3.Dot(along, n), other = Vector3.zero; other[c] = 1;
                flip[i] = Vector3.Dot(Vector3.Cross(n, t), to.inverse.MultiplyVector(other)) < 0 ? -1 : 1;
            }
            Mesh m = CanopyMesh.Build(verts, normals, ups, uv, along, flip, p, PQS.cacheIndices[0], Spacing(q), PQSMod_KerbinGround.LeafLight, KerbinPlants.Step(q), KerbinPlants.Share(q)); m.UploadMeshData(true); s.mesh = m;
            s.thing = new GameObject("canopy") { layer = q.gameObject.layer }; s.thing.transform.SetParent(own, false); s.thing.AddComponent<MeshFilter>().sharedMesh = m; s.renderer = s.thing.AddComponent<MeshRenderer>(); s.renderer.sharedMaterial = material;
            if (KerbinPlants.Step(q) > 0)
            {
                int side = 14 * KerbinPlants.Step(q) + 1; s.woods = new Texture2D(side, side, TextureFormat.RGFloat, false, true) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear }; s.woods.LoadRawTextureData((IntPtr)KerbinPlants.Woods(q), side * side * 8); s.woods.Apply(false, true);
                var block = new MaterialPropertyBlock(); block.SetTexture(woods, s.woods); s.renderer.SetPropertyBlock(block);
            }
            s.renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; s.on = true;
            s.renderer.motionVectorGenerationMode = MotionVectorGenerationMode.Camera;       // or Unity draws every layer again, uncut; the right motion comes from tools/planetMotion
        }
    }
}

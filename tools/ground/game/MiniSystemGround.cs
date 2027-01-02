// Puts our own ground (Ground.shader) on Kerbin's terrain tiles instead of Parallax's and sows our thick grass (Tiles.compute, Grass.shader) instead of its two grasses. Parallax goes on making the tiles, cutting them fine near the camera, and its other plants.
// In flight and under 30 km only; anywhere else Parallax's own material is back. Test commands (FarmAgent) only when built with TUNE=1.
using Atmosphere; using System; using System.Collections.Generic; using System.Globalization; using System.IO; using System.Linq; using HarmonyLib; using Parallax; using UnityEngine; using UnityEngine.Rendering;
[assembly: KSPAssembly("MiniSystemGround", 1, 0)]
[assembly: KSPAssemblyDependency("Parallax", 1, 0)]
[assembly: KSPAssemblyDependency("MiniSystemKerbinGround", 1, 0)]
namespace MiniSystem
{
    [KSPAddon(KSPAddon.Startup.MainMenu, true)]
    public unsafe class Ground : MonoBehaviour
    {
        const string Body = "Kerbin"; const double Top = 30000; const float Range = 200; static readonly HashSet<string> Theirs = new HashSet<string> { "Kerbin-KerbinGrass", "Kerbin-KerbinGrassTall" };
        public static bool On = true, Grass = true, Bumps = true; static bool applied; static Material ground, blades; static ComputeShader sow; static int kernel;
        static readonly AccessTools.FieldRef<ScatterData, Scatter> scatter = AccessTools.FieldRefAccess<ScatterData, Scatter>("scatter"); static readonly AccessTools.FieldRef<TerrainShaderQuadData, MeshRenderer> renderer_ = AccessTools.FieldRefAccess<TerrainShaderQuadData, MeshRenderer>("quadMeshRenderer");

        void Start()
        {
            DontDestroyOnLoad(this); string dir = Path.GetFullPath(Path.Combine(KSPUtil.ApplicationRootPath, "GameData/MiniSystem/PluginData/Ground")); var a = AssetBundle.LoadFromFile(dir + "/ground.bundle"); var b = AssetBundle.LoadFromFile(dir + "/pictures.bundle"); if (a == null || b == null) { Debug.LogError("[MiniSystem] ground: no bundles, Parallax's ground stays"); return; }
            var s = a.LoadAllAssets<Shader>(); sow = a.LoadAllAssets<ComputeShader>().FirstOrDefault(); Shader g = s.FirstOrDefault(x => x.name == "MiniSystem/Ground"), h = s.FirstOrDefault(x => x.name == "MiniSystem/Grass"); if (g == null || !g.isSupported) { Debug.LogError("[MiniSystem] ground shader NOT loaded, Parallax's ground stays"); return; }
            ground = new Material(g); foreach (string l in b.LoadAllAssets<TextAsset>()[0].text.Split('\n')) { var v = l.Trim().Split(' '); if (v.Length < 6) continue; string K = v[0] == "rock" ? "_Rock" : v[0] == "cliff" ? "_Cliff" : v[0] == "turf" ? "_Turf" : "_Meadow"; float[] f = v.Skip(1).Select(x => float.Parse(x, CultureInfo.InvariantCulture)).ToArray(); ground.SetTexture(K + "A", b.LoadAsset<Texture2D>(v[0] + "_a")); ground.SetTexture(K + "B", b.LoadAsset<Texture2D>(v[0] + "_b")); ground.SetVector(K + "M", new Vector4(f[0], f[1])); ground.SetVector(K + "C", new Vector4(f[2], f[3], f[4])); }
            lineMap = b.LoadAsset<Texture2D>("lines"); Shader.SetGlobalTexture("_GrLines", lineMap); kindMap = b.LoadAsset<Texture2D>("params"); Shader.SetGlobalTexture("_GrParams", kindMap); a.Unload(false); b.Unload(false); ground.SetFloat("_Range", Range);
            if (h != null && h.isSupported && sow != null && SystemInfo.supportsComputeShaders) { blades = new Material(h); blades.SetFloat("_Foot", .24f); kernel = sow.FindKernel("Sow"); } else Debug.LogError("[MiniSystem] grass shader NOT loaded, Parallax's grass stays");
            var p = new Harmony("MiniSystem.Ground"); p.Patch(AccessTools.Method(typeof(TerrainShaderQuadData), "Initialize"), prefix: new HarmonyMethod(typeof(Ground), nameof(Mark))); p.Patch(AccessTools.Method(typeof(TerrainShaderQuadData), "DetermineMaterial"), postfix: new HarmonyMethod(typeof(Ground), nameof(Which)));
            p.Patch(AccessTools.Method(typeof(TerrainShaderQuadData), "Cleanup"), postfix: new HarmonyMethod(typeof(Ground), nameof(Gone))); p.Patch(AccessTools.Method(typeof(TerrainShaderQuadData), "OnQuadNormalUpdate"), postfix: new HarmonyMethod(typeof(Ground), nameof(Gone))); p.Patch(AccessTools.Method(typeof(CloudsRaymarchedVolume), "UpdateShaderParams"), postfix: new HarmonyMethod(typeof(Ground), nameof(Layer))); p.Patch(AccessTools.Method(typeof(ScatterData), "Evaluate"), prefix: new HarmonyMethod(typeof(Ground), nameof(Leave)));
            Camera.onPreCull += Before; Camera.onPreRender += Each;
            #if TUNE
            Tune();
            #endif
            Debug.Log("[MiniSystem] ground ready, grass " + (blades != null));
        }
        void OnDestroy() { Camera.onPreCull -= Before; Camera.onPreRender -= Each; foreach (var x in sown.Values) x.Dispose(); sown.Clear(); foreach (var x in tiles.Concat(args).Concat(tuft ?? new ComputeBuffer[0])) x?.Dispose(); }

        // ---- the tiles' material, and where grass may stand (KerbinPlants) in the mesh colour's alpha, which Parallax carries on into its finer mesh
        static bool Ours(PQ q) { return q != null && q.sphereRoot != null && q.sphereRoot.name == Body; }
        static void Mark(TerrainShaderQuadData __instance)
        {
            PQ q = __instance.quad; if (!Ours(q)) return; float* w = KerbinPlants.Of(q); if (w == null || q.mesh == null) return; Color[] c = q.mesh.colors; if (c.Length != KerbinPlants.Count) return; for (int i = 0; i < c.Length; i++) c[i].a = Mathf.Clamp01(w[i * KerbinPlants.Values + KerbinPlants.Green]); q.mesh.colors = c;
        }
        static void Which(TerrainShaderQuadData __instance, ref Material __result) { if (applied && Ours(__instance.quad)) __result = ground; }
        static void Gone(TerrainShaderQuadData __instance) { if (sown.TryGetValue(__instance.quad, out ComputeBuffer b)) { b.Dispose(); sown.Remove(__instance.quad); } }
        static bool Leave(ScatterData __instance) { return !(applied && Grass && blades != null && Theirs.Contains(scatter(__instance).scatterName)); }
        void Update()
        {
            Camera c = HighLogic.LoadedSceneIsFlight && FlightCamera.fetch != null ? FlightCamera.fetch.mainCamera : null; CelestialBody b = c == null ? null : FlightGlobals.currentMainBody; double h = b == null ? 1e9 : (c.transform.position - b.position).magnitude - b.Radius; bool want = On && ground != null && b != null && b.bodyName == Body && h < (applied ? Top * 1.05 : Top); if (want == applied) return;
            applied = want; if (want) lat0 = 1e9; foreach (var d in PQSMod_Parallax.terrainQuadData.Values) if (Ours(d.quad) && renderer_(d) != null) { d.quadMaterial = d.DetermineMaterial(); d.ApplyMaterial(); } if (!applied) { foreach (var x in sown.Values) x.Dispose(); sown.Clear(); }
        }

        // ---- where the camera stands in every pattern, in doubles
        static readonly Vector3d[] size = { new Vector3d(170, 1, 170), new Vector3d(47, 1, 47), new Vector3d(13, 1, 13), new Vector3d(4.1, 1, 4.1), new Vector3d(70, 40, 70), new Vector3d(11, 8, 11), new Vector3d(13, 7, 13), new Vector3d(3.1, 2, 3.1), new Vector3d(21, 1, 21), new Vector3d(2600, 1, 2600), new Vector3d(800, 1, 800), new Vector3d(22, 1, 5), new Vector3d(7, 1, 1.8), new Vector3d(260, 1, 70) };          // Common.cginc, N2 and N3
        static readonly Vector4[] cell = new Vector4[14], rest = new Vector4[14], hex = new Vector4[15], flat = new Vector4[16]; static double lat0 = 1e9, lon0; static Vector3d X, Y, Z; static float flatNext; static readonly List<KeyValuePair<Transform, Vector4>> feet = new List<KeyValuePair<Transform, Vector4>>();
        static double Wrap(double a) { return a - 360 * Math.Floor((a + 180) / 360); }
        static void Frame(Camera c, CelestialBody b)
        {
            Vector3 eye = c.transform.position; double la = b.GetLatitude(eye), lo = b.GetLongitude(eye); if (lat0 > 90 || Math.Abs(la - lat0) > 6 || Math.Abs(Wrap(lo - lon0)) * Math.Cos(la * Math.PI / 180) > 6) { lat0 = Math.Round(la / 5) * 5; double step = 360 / Math.Max(1, Math.Round(72 * Math.Cos(lat0 * Math.PI / 180))); lon0 = Wrap(Math.Round(lo / step) * step); }          // a new frame every 90 km or more: the only place where patterns jump. From a fixed net, so that a mountain has the same channels and snow in every flight
            Y = b.GetSurfaceNVector(lat0, lon0); Vector3d n = b.GetSurfaceNVector(lat0 + 90, lon0); Z = (n - Y * Vector3d.Dot(n, Y)).normalized; X = Vector3d.Cross(Y, Z); Vector3d d = (Vector3d)eye - (b.position + Y * b.Radius), t = new Vector3d(Vector3d.Dot(X, d), Vector3d.Dot(Y, d), Vector3d.Dot(Z, d));
            for (int k = 0; k < size.Length; k++) { double x = t.x / size[k].x, y = t.y / size[k].y, z = t.z / size[k].z, i = Math.Floor(x), j = Math.Floor(y), l = Math.Floor(z); cell[k] = new Vector4((float)i, (float)j, (float)l); rest[k] = new Vector4((float)(x - i), (float)(y - j), (float)(z - l)); }
            float W = ground.GetVector("_RockM").x, V = ground.GetVector("_CliffM").x, Q = ground.GetVector("_TurfM").x; for (int k = 0; k < 15; k++) { int side = k == 6 || k > 12 ? 1 : (k > 6 ? k - 1 : k) % 3; double s = .55 * (k < 3 ? W : k < 6 ? V : k > 12 ? (k == 13 ? Q : Q * 7) : k > 9 ? W / 7 : k > 6 ? V * 6 : ground.GetVector("_MeadowM").x), u = side == 0 ? t.z : t.x, v = side == 1 ? t.z : t.y;          // by three sides: rock, cliff, the cliff 6 times as large, the rock's grain at a 7th; 6: meadow; 13, 14: turf, and 7 times as large
                double x = (u - .57735027 * v) / s, y = 1.15470054 * v / s; hex[k] = new Vector4((float)Math.Floor(x), (float)Math.Floor(y), (float)(x - Math.Floor(x)), (float)(y - Math.Floor(y))); }
            Vector3d up = ((Vector3d)eye - b.position); double r = up.magnitude; up /= r; Shader.SetGlobalVector("_GrX", (Vector3)X); Shader.SetGlobalVector("_GrY", (Vector3)Y); Shader.SetGlobalVector("_GrZ", (Vector3)Z); Shader.SetGlobalVector("_GrEye", new Vector4(eye.x, eye.y, eye.z, c.projectionMatrix.m11 * c.pixelHeight / 2)); Shader.SetGlobalVector("_GrUp", new Vector4((float)up.x, (float)up.y, (float)up.z, (float)(r - b.Radius)));
            { Vector2 at(Vector3d w) { double y = b.GetLatitude(w), x = b.GetLongitude(w); return new Vector2((float)(Wrap(x) / 360 + .5), (float)(y / 180 + .5)); } Vector2 m = at(eye), e = at((Vector3d)eye + X * 5000) - m, f = at((Vector3d)eye + Z * 5000) - m; if (Mathf.Abs(e.x) > .5f) e.x -= Mathf.Sign(e.x); if (Mathf.Abs(f.x) > .5f) f.x -= Mathf.Sign(f.x); Shader.SetGlobalVector("_GrMap", m); Shader.SetGlobalVector("_GrMapD", new Vector4(e.x, e.y, f.x, f.y) / 5000); }          // place on the map of snow and tree lines
            Shader.SetGlobalFloat("_GrR", (float)b.Radius); Vector3d sun = (Planetarium.fetch.Sun.position - b.position).normalized; Shader.SetGlobalVector("_GrSun", new Vector4((float)Vector3d.Dot(sun, up), 0, 0, 0)); Sky(eye, b); Shader.SetGlobalVectorArray("_GrI", cell); Shader.SetGlobalVectorArray("_GrF", rest); Shader.SetGlobalVectorArray("_GrH", hex);
        }
        // where cloud hides the sky, for the snow's blue fill: 24 x 24 points 8 km apart round the camera. The next grid is made a few points a frame and shown when whole: all of it at once (some 40 ms) only at the start and after a jump. r, g, b, a: cloud anywhere above 0, 2, 4, 6 km (0 none .. 1 overcast)
        const int Points = 24, PointsAFrame = 4; const float Apart = 8000; static readonly float[] heights = { 300, 800, 1400, 2100, 2900, 3800, 4800, 6000, 7500, 9500 };
        static readonly Dictionary<CloudsRaymarchedVolume, int> layers = new Dictionary<CloudsRaymarchedVolume, int>(); static readonly List<CloudsRaymarchedVolume> seen = new List<CloudsRaymarchedVolume>();
        static readonly string[] NotCloud = { "Ambience", "AuroraCurtain", "SnowParticles" }; static Texture2D sky; static readonly Color32[] skyPixels = new Color32[Points * Points];
        static CelestialBody skyBody; static Vector2d skyShown, skyNext; static Vector3d skyX, skyZ, nextX, nextZ, nextUp; static int skyAt, skyFrame; static float skyMs;
        static void Layer(CloudsRaymarchedVolume __instance) { layers[__instance] = Time.frameCount; }
        static void Sky(Vector3 eye, CelestialBody b)
        {
            if (sky == null) sky = new Texture2D(Points, Points, TextureFormat.RGBA32, false, true) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            bool anew = skyBody != b || ((Vector3d)eye - b.GetWorldSurfacePosition(skyShown.x, skyShown.y, 0)).magnitude > 60000;
            if (anew || Time.frameCount != skyFrame)
            {
                skyFrame = Time.frameCount; seen.Clear(); foreach (var l in layers) if (Time.frameCount - l.Value < 30 && l.Key.CloudTypes.Count > 0 && Array.IndexOf(NotCloud, l.Key.CloudTypes[0].TypeName) < 0) seen.Add(l.Key);          // not the layers that only drive sounds, particles and auroras
                if (anew) { skyBody = b; skyAt = 0; }
                // kept as latitude and longitude, axes found anew: the world's axes turn against the planet
                if (skyAt == 0) skyNext = new Vector2d(b.GetLatitude(eye), b.GetLongitude(eye));
                Axes(b, skyNext, out nextUp, out nextX, out nextZ); Vector3d middle = b.GetWorldSurfacePosition(skyNext.x, skyNext.y, 0);
                var clock = System.Diagnostics.Stopwatch.StartNew(); for (int to = anew ? Points * Points : Math.Min(skyAt + PointsAFrame, Points * Points); skyAt < to; skyAt++) skyPixels[skyAt] = Cloud(b, (middle + nextX * ((skyAt % Points + .5 - Points / 2) * Apart) + nextZ * ((skyAt / Points + .5 - Points / 2) * Apart) - b.position).normalized);
                if (!anew) skyMs = (float)clock.Elapsed.TotalMilliseconds;
                if (skyAt == Points * Points) { sky.SetPixels32(skyPixels); sky.Apply(false); skyShown = skyNext; skyAt = 0; }
            }
            Vector3d up; Axes(b, skyShown, out up, out skyX, out skyZ); Vector3d d = b.GetWorldSurfacePosition(skyShown.x, skyShown.y, 0) - (Vector3d)eye; Shader.SetGlobalTexture("_GrSky", sky); Shader.SetGlobalVector("_GrSkyM", new Vector4((float)Vector3d.Dot(skyX, d), (float)Vector3d.Dot(skyZ, d), 1 / (Points * Apart), 0));
            Shader.SetGlobalVector("_GrSkyX", (Vector3)skyX); Shader.SetGlobalVector("_GrSkyZ", (Vector3)skyZ);
        }
        static void Axes(CelestialBody b, Vector2d at, out Vector3d up, out Vector3d x, out Vector3d z) { up = b.GetSurfaceNVector(at.x, at.y); z = b.GetSurfaceNVector(at.x + 90, at.y); z = (z - up * Vector3d.Dot(z, up)).normalized; x = Vector3d.Cross(up, z); }
        static Color32 Cloud(CelestialBody b, Vector3d dir)
        {
            float a0 = 0, a2 = 0, a4 = 0, a6 = 0; foreach (float h in heights) { Vector3 at = b.position + dir * (b.Radius + h); float most = 0; foreach (var v in seen) most = Mathf.Max(most, v.SampleCoverage(at, out _)); a0 = Mathf.Max(a0, most); if (h > 2000) a2 = Mathf.Max(a2, most); if (h > 4000) a4 = Mathf.Max(a4, most); if (h > 6000) a6 = Mathf.Max(a6, most); }
            Color32 c = default; byte Hide(float x) => (byte)(255 * Mathf.SmoothStep(0, 1, (x - CloudFrom) / (CloudFull - CloudFrom))); c.r = Hide(a0); c.g = Hide(a2); c.b = Hide(a4); c.a = Hide(a6); return c;
        }
        public static float CloudFrom = .02f, CloudFull = .3f;
        // the ground stays as the game knows it under everything that stands on it: the 16 lowest parts of craft near the ground, looked up twice a second
        static void Feet()
        {
            if (Time.time > flatNext || Time.time < flatNext - 2)
            {
                flatNext = Time.time + .5f; feet.Clear(); var all = new List<KeyValuePair<float, KeyValuePair<Transform, Vector4>>>(); foreach (Vessel v in FlightGlobals.VesselsLoaded) { if (v == null || v.heightFromTerrain > 200 || v.heightFromTerrain < 0) continue; Vector3 up = v.upAxis;
                    foreach (Part p in v.parts) { if (p == null) continue; Collider k = p.collider; Vector3 m = k != null ? k.bounds.center : p.transform.position; float r = Mathf.Clamp(k != null ? k.bounds.extents.magnitude : 1, .4f, 8); float high = (float)(v.mainBody.GetAltitude(m) - v.terrainAltitude) - r; if (high < 3) all.Add(new KeyValuePair<float, KeyValuePair<Transform, Vector4>>(high, new KeyValuePair<Transform, Vector4>(p.transform, new Vector4(p.transform.InverseTransformPoint(m).x, p.transform.InverseTransformPoint(m).y, p.transform.InverseTransformPoint(m).z, r + (v.isEVA ? .3f : 1))))); } }
                feet.AddRange(all.OrderBy(x => x.Key).Take(16).Select(x => x.Value));
            }
            int n = 0; var sum = Vector3.zero; foreach (var f in feet) if (f.Key != null) { Vector3 m = f.Key.TransformPoint(f.Value); flat[n++] = new Vector4(m.x, m.y, m.z, f.Value.w); sum += m; } Shader.SetGlobalFloat("_GrFlats", n); if (n == 0) return; sum /= n; float far = 0; for (int i = 0; i < n; i++) far = Mathf.Max(far, Vector3.Distance(sum, flat[i]) + flat[i].w + 3); Shader.SetGlobalVectorArray("_GrFlat", flat); Shader.SetGlobalVector("_GrCraft", new Vector4(sum.x, sum.y, sum.z, far));
        }
        static void Each(Camera c) { if (applied) Shader.SetGlobalFloat("_GrTess", Bumps && FlightCamera.fetch != null && c == FlightCamera.fetch.mainCamera ? 1 : 0); }          // no bumps in the reflection probe's pictures
        static void Before(Camera c)
        {
            if (!applied || FlightCamera.fetch == null || c != FlightCamera.fetch.mainCamera || FlightGlobals.currentMainBody == null) return; Frame(c, FlightGlobals.currentMainBody); Feet(); if (Grass && blades != null) Sow(c);
        }

        // ---- grass
        static Texture2D kindMap, lineMap;          // held here: a texture only the shaders know is freed at the next scene change, and they read grey
        struct V { public Vector3 p, n; public Color c; }
        static readonly Dictionary<PQ, ComputeBuffer> sown = new Dictionary<PQ, ComputeBuffer>(); static ComputeBuffer[] tiles = new ComputeBuffer[3], args = new ComputeBuffer[3]; static readonly int[] most = { 2048, 16384, 24576 }; static ComputeBuffer[] tuft; static Material[] kinds; static int diagonal = -1; static readonly Plane[] planes = new Plane[6]; static readonly Vector4[] sides = new Vector4[6];
        static ComputeBuffer Quad(PQ q)
        {
            if (sown.TryGetValue(q, out ComputeBuffer b)) return b; Vector3[] p = q.mesh.vertices, n = q.mesh.normals; Color[] c = q.mesh.colors; if (p.Length != 225 || n.Length != 225 || c.Length != 225) return null; PQSMod_Parallax.quadPlanetUVs.TryGetValue(q, out Vector3[] uv);
            if (diagonal < 0) { int[] t = q.mesh.triangles; for (int i = 0; i < t.Length && diagonal < 0; i += 3) { var s = new[] { t[i], t[i + 1], t[i + 2] }; if (s.Contains(0) && s.Contains(16)) diagonal = 1; else if (s.Contains(1) && s.Contains(15)) diagonal = 0; } }
            var v = new V[225]; for (int i = 0; i < 225; i++) { if (uv != null && uv[i].z < .5f) c[i].a = 0; v[i] = new V { p = p[i], n = n[i], c = c[i] }; } b = new ComputeBuffer(225, 40); b.SetData(v); return sown[q] = b;          // uv.z: 0 where the game wants no plants (space center)
        }
        static void Sow(Camera c)
        {
            if (tuft == null) { tuft = new[] { Tuft(260, 1.15f, .015f, 4, 1), Tuft(100, 1.15f, .036f, 2, 2), Tuft(130, 2.3f, .12f, 1, 3) }; kinds = new Material[3]; for (int k = 0; k < 3; k++) { tiles[k] = new ComputeBuffer(most[k], 48, ComputeBufferType.Append); args[k] = new ComputeBuffer(5, 4, ComputeBufferType.IndirectArguments); args[k].SetData(new uint[] { (uint)tuft[k].count, 0, 0, 0, 0 }); kinds[k] = new Material(blades); kinds[k].SetBuffer("_Tiles", tiles[k]); kinds[k].SetBuffer("_Blades", tuft[k]); } }
            Vector3 eye = c.transform.position; GeometryUtility.CalculateFrustumPlanes(c, planes); for (int i = 0; i < 6; i++) sides[i] = new Vector4(planes[i].normal.x, planes[i].normal.y, planes[i].normal.z, planes[i].distance); for (int k = 0; k < 3; k++) { tiles[k].SetCounterValue(0); sow.SetBuffer(kernel, new[] { "_Near", "_Mid", "_Wide" }[k], tiles[k]); }
            foreach (string n in new[] { "_GrX", "_GrY", "_GrZ", "_GrEye", "_GrUp", "_GrCraft", "_GrMap", "_GrMapD" }) sow.SetVector(n, Shader.GetGlobalVector(n)); sow.SetTexture(kernel, "_GrParams", kindMap); sow.SetFloat("_GrR", Shader.GetGlobalFloat("_GrR")); sow.SetFloat("_GrFlats", Shader.GetGlobalFloat("_GrFlats")); sow.SetVectorArray("_GrI", cell); sow.SetVectorArray("_GrF", rest); sow.SetVectorArray("_GrFlat", flat); sow.SetVectorArray("_Planes", sides); sow.SetVector("_Tint", Tint); sow.SetFloat("_Range", Range); quads = 0;
            foreach (var x in PQSMod_Parallax.terrainQuadData)
            {
                PQ q = x.Key; if (q == null || !x.Value.isMaxLevel || !q.isVisible || !Ours(q) || q.mesh == null || q.meshRenderer == null) continue; if (q.meshRenderer.bounds.SqrDistance(eye) > Range * Range) { Gone(x.Value); continue; } if (q.isQueuedForNormalUpdate) continue; ComputeBuffer b = Quad(q); if (b == null) continue;
                int sub = Mathf.Clamp(Mathf.RoundToInt(q.meshRenderer.localToWorldMatrix.MultiplyVector(q.mesh.vertices[1] - q.mesh.vertices[0]).magnitude / 1.05f / 2) * 2, 2, 80); sow.SetBuffer(kernel, "_Quad", b); sow.SetMatrix("_ToWorld", q.meshRenderer.localToWorldMatrix); sow.SetInt("_Sub", sub); sow.SetInt("_Diagonal", diagonal); sow.SetInt("_Seed", q.name.GetHashCode() & 0xffff); int g = (14 * sub + 7) / 8; sow.Dispatch(kernel, g, g, 1); quads++;
            }
            var all = new Bounds(eye, Vector3.one * 2 * Range); for (int k = 0; k < 3; k++) { if ((Parts >> k & 1) == 0) continue; ComputeBuffer.CopyCount(tiles[k], args[k], 4); Graphics.DrawProceduralIndirect(kinds[k], all, MeshTopology.Triangles, args[k], 0, c, null, k < Shadows ? ShadowCastingMode.On : ShadowCastingMode.Off, true, 15); }
        }
        struct Corner { public Vector3 v, n; public Vector2 u; }
        static int quads; public static int Parts = 7, Shadows = 1; static Vector4 Tint = new Vector4(1.75f, 1.75f, 1.45f);
        static ComputeBuffer Tuft(int blades, float side, float wide, int cuts, int seed)
        {
            var q = new System.Random(seed); Func<float> r = () => (float)q.NextDouble(); var p = new List<Vector3>(); var n = new List<Vector3>(); var u = new List<Vector2>(); var t = new List<int>();
            for (int b = 0; b < blades; b++) { float a = r() * 6.283f, h = .15f + .24f * r() * r() + .07f * r(), lean = h * (.3f + .9f * r()), w = wide * (.7f + .6f * r()), id = r(); var o = new Vector3((r() - .5f) * side, -.02f, (r() - .5f) * side); var f = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a)); var s = new Vector3(-f.z, 0, f.x);
                for (int k = 0; k <= cuts; k++) { float y = (float)k / cuts; var c = o + f * lean * y * y + Vector3.up * h * (y - .25f * y * y * lean / h); int i = p.Count; var m = (Vector3.up * .6f + s * .5f - f * y * .4f).normalized; if (k == cuts) { p.Add(c); n.Add(m); u.Add(new Vector2(id, 1)); } else { float e = w * .5f * (1 - .55f * y); p.Add(c - s * e); p.Add(c + s * e); n.Add(m); n.Add((m - s).normalized); u.Add(new Vector2(id, y)); u.Add(new Vector2(id, y)); if (k + 1 == cuts) t.AddRange(new[] { i, i + 2, i + 1 }); else t.AddRange(new[] { i, i + 2, i + 1, i + 1, i + 2, i + 3 }); } } }
            var g = new ComputeBuffer(t.Count, 32); g.SetData(t.Select(i => new Corner { v = p[i], n = n[i], u = u[i] }).ToArray()); return g;
        }

        #if TUNE
        // Ground.set old= (1: snow line as before Wander) on= grass= bumps= brown= light= tint=r,g,b | Ground.state | Ground.cam lat= lon= up= heading= pitch= fov= go= (m/s) on=
        static TestEye eyeAt;
        static void Tune()
        {
            const string key = "FarmAgent.commands"; var all = AppDomain.CurrentDomain.GetData(key) as Dictionary<string, Func<Dictionary<string, string>, string>>; if (all == null) AppDomain.CurrentDomain.SetData(key, all = new Dictionary<string, Func<Dictionary<string, string>, string>>()); var C = CultureInfo.InvariantCulture;
            all["Ground.set"] = a => { foreach (var x in a) switch (x.Key) { case "on": On = x.Value == "1"; break; case "grass": Grass = x.Value == "1"; break; case "bumps": Bumps = x.Value == "1"; break; case "brown": ground.SetFloat("_Brown", float.Parse(x.Value, C)); break; case "parts": Parts = int.Parse(x.Value); break; case "old": Shader.SetGlobalFloat("_GrOld", float.Parse(x.Value, C)); break; case "shadows": Shadows = int.Parse(x.Value); break; case "cover": Shader.SetGlobalFloat("_GrSkyOff", x.Value == "1" ? 0 : 1); break; case "sky": float sk = float.Parse(x.Value, C); ground.SetFloat("_Sky", sk); blades.SetFloat("_Sky", sk); if (kinds != null) foreach (var m in kinds) m.SetFloat("_Sky", sk); break; case "light": ground.SetFloat("_Light", float.Parse(x.Value, C)); break; case "tint": var t = x.Value.Split(','); Tint = new Vector4(float.Parse(t[0], C), float.Parse(t[1], C), float.Parse(t[2], C)); break; } return "ok"; };
            all["Ground.cam"] = a => { if (eyeAt == null) { var o = new GameObject("groundEye"); DontDestroyOnLoad(o); eyeAt = o.AddComponent<TestEye>(); } Func<string, float, float> N = (k, d) => a.TryGetValue(k, out string v) ? float.Parse(v, C) : d; FloatingOrigin.ResetTerrainShaderOffset();          // the game adds up how far the origin has moved and Parallax lays its pictures by that: after jumps across the planet they come out in blocks
                eyeAt.on = N("on", 1) > 0; eyeAt.lat = double.Parse(a.TryGetValue("lat", out string l) ? l : "0", C); eyeAt.lon = double.Parse(a.TryGetValue("lon", out l) ? l : "0", C); eyeAt.up = N("up", 1.7f); eyeAt.heading = N("heading", 0); eyeAt.pitch = N("pitch", 0); eyeAt.fov = N("fov", 60); eyeAt.go = N("go", 0); eyeAt.since = Time.time; return "cam"; };
            all["Ground.eva"] = a => { Vessel v = FlightGlobals.ActiveVessel; var k = v.GetVesselCrew(); if (k.Count == 0) return "no crew"; Part p = k[0].KerbalRef != null ? k[0].KerbalRef.InPart : v.parts.First(x => x.protoModuleCrew.Contains(k[0])); return "out: " + (FlightEVA.fetch.spawnEVA(k[0], p, p.airlock, true) != null); };
            all["Ground.drop"] = a => { var k = FlightGlobals.ActiveVessel.evaController; if (k == null) return "no kerbal"; k.fsm.RunEvent(k.On_ladderLetGo); return k.fsm.currentStateName; };
            // gentle bare rock among the tiles that are up: nearest points to the craft
            all["Ground.find"] = a => { var o = new List<KeyValuePair<double, string>>(); Vector3 me = FlightGlobals.ActiveVessel.transform.position; var body = FlightGlobals.currentMainBody; foreach (var x in PQSMod_Parallax.terrainQuadData) { PQ q = x.Key; if (q == null || !x.Value.isMaxLevel || !Ours(q) || q.mesh == null) continue; Vector3[] p = q.mesh.vertices, n = q.mesh.normals; Color[] c = q.mesh.colors; if (c.Length != 225) continue;
                for (int i = 0; i < 225; i += 7) { Color k = c[i]; float hi = Mathf.Max(k.r, k.g, k.b), lo = Mathf.Min(k.r, k.g, k.b); if (k.a > .2f || (hi - lo) / Mathf.Max(hi, .01f) > .17f || hi > .45f) continue; Vector3 w = q.meshRenderer.localToWorldMatrix.MultiplyPoint(p[i]); if (Vector3.Dot(q.meshRenderer.localToWorldMatrix.MultiplyVector(n[i]).normalized, ((Vector3d)w - body.position).normalized) < .975f) continue; double la = body.GetLatitude(w), lo2 = body.GetLongitude(w); o.Add(new KeyValuePair<double, string>(Vector3.Distance(w, me), la.ToString("F5", C) + " " + lo2.ToString("F5", C) + " " + body.GetAltitude(w).ToString("F0", C) + " m")); } } return o.Count + ": " + string.Join(" | ", o.OrderBy(x => x.Key).Take(6).Select(x => x.Key.ToString("F0", C) + " m off " + x.Value)); };
            all["Ground.reload"] = a => { var k = AssetBundle.LoadFromFile("Z:" + a["file"]); var s = k.LoadAllAssets<Shader>(); ground.shader = s.First(x => x.name == "MiniSystem/Ground"); blades.shader = s.First(x => x.name == "MiniSystem/Grass"); if (kinds != null) foreach (var x in kinds) x.shader = blades.shader; sow = k.LoadAllAssets<ComputeShader>()[0]; k.Unload(false); return "reloaded " + ground.shader.isSupported; };
            all["Ground.state"] = a => { var s = "applied " + applied + " grass " + Grass + " bumps " + Bumps + " quads " + quads + " of " + PQSMod_Parallax.terrainQuadData.Count + " diagonal " + diagonal + " feet " + feet.Count + " frame " + lat0 + " " + lon0.ToString("F2", C) + " cloud " + skyPixels[Points * Points / 2 + Points / 2] + " overcast " + skyPixels.Count(x => x.r > 127) + "/" + Points * Points + " layers " + seen.Count + " skyms " + skyMs.ToString("F2", C); if (args[0] != null) foreach (var x in args) { var n = new uint[5]; x.GetData(n); s += " | " + n[0] + " x " + n[1]; } return s; };
        }
        #endif
    }
    #if TUNE
    // test only: a camera that stands on the ground, wherever the craft is
    [DefaultExecutionOrder(32000)]
    public class TestEye : MonoBehaviour
    {
        public bool on; bool was; public double lat, lon; public float up, heading, pitch, fov, go, since;
        void LateUpdate()
        {
            if (!on && was && FlightCamera.fetch != null) { was = false; Transform m = FlightCamera.fetch.mainCamera.transform; m.localPosition = Vector3.zero; m.localRotation = Quaternion.identity; } was = on;
            if (!on || !HighLogic.LoadedSceneIsFlight || FlightCamera.fetch == null) return; CelestialBody b = FlightGlobals.currentMainBody; double way = go * (Time.time - since) / b.Radius * 180 / Math.PI, lat = this.lat + way * Math.Cos(heading * Math.PI / 180), lon = this.lon + way * Math.Sin(heading * Math.PI / 180) / Math.Cos(this.lat * Math.PI / 180); Vector3d n = b.GetSurfaceNVector(lat, lon), north = (b.GetSurfaceNVector(lat + 90, lon)).normalized; double h = Math.Max(0, b.pqsController.GetSurfaceHeight(b.GetRelSurfaceNVector(lat, lon)) - b.Radius); Vector3 at = b.GetWorldSurfacePosition(lat, lon, h);
            if (Physics.Raycast(at + (Vector3)n * 60, -(Vector3)n, out RaycastHit hit, 200, 1 << 15)) at = hit.point; FlightCamera.fetch.mainCamera.transform.localPosition = Vector3.zero; FlightCamera.fetch.mainCamera.transform.localRotation = Quaternion.identity; Transform t = FlightCamera.fetch.transform; t.position = at + (Vector3)n * up; t.rotation = Quaternion.LookRotation((Vector3)north, (Vector3)n) * Quaternion.Euler(pitch, heading, 0); FlightCamera.fetch.SetFoV(fov);
        }
    }
    #endif
}

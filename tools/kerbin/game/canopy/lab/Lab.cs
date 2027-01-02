// The canopy offline, in the same Unity as the game's: Parallax's own tree models and textures on a piece of our Kerbin (patch.py), the canopy by the game's own mesh code and shader.
// Lab.Bake: photographs the trees from above -> broad.raw.png, needle.raw.png (crowns.py makes the canopy's pictures of them). Lab.Shoot: LAB_VIEWS = patch:x:z:height:heading:pitch:fov,.. (m from the
// patch's middle), each twice: _canopy (trees to 3.3 km, canopy beyond) and _trees (single trees all the way: what it should look like).
using System; using System.Collections.Generic; using System.Globalization; using System.IO; using UnityEngine; using UnityEngine.Rendering; using MiniSystem;
public static unsafe class Lab
{
    static string dir = Environment.GetEnvironmentVariable("LAB_OUT"), pics = Environment.GetEnvironmentVariable("LAB_PICS"); static readonly float LeafLight = float.Parse(Environment.GetEnvironmentVariable("LAB_LIGHT") ?? ".86", CultureInfo.InvariantCulture), Density = float.Parse(Environment.GetEnvironmentVariable("LAB_DENSITY"), CultureInfo.InvariantCulture) * 1e-6f;        // trees per m2: config.py
    static float F(string s) { return float.Parse(s, CultureInfo.InvariantCulture); }
    static Color Tint(string key) { var v = Environment.GetEnvironmentVariable(key).Split(','); return new Color(F(v[0]), F(v[1]), F(v[2]), 1); }
    static Mesh Model(string name)
    {
        using (var r = new BinaryReader(File.OpenRead(dir + "/" + name + ".mesh"))) { int n = r.ReadInt32(), k = r.ReadInt32(); var p = new Vector3[n]; var q = new Vector3[n]; var t = new Vector2[n]; var g = new Vector4[n]; var a = new int[k];
            for (int i = 0; i < n; i++) { p[i] = new Vector3(r.ReadSingle(), r.ReadSingle(), r.ReadSingle()); q[i] = new Vector3(r.ReadSingle(), r.ReadSingle(), r.ReadSingle()); t[i] = new Vector2(r.ReadSingle(), r.ReadSingle()); g[i] = new Vector4(r.ReadSingle(), r.ReadSingle(), r.ReadSingle(), r.ReadSingle()); }
            for (int i = 0; i < k; i++) a[i] = r.ReadInt32(); return new Mesh { vertices = p, normals = q, uv = t, tangents = g, triangles = a }; }
    }
    static Texture2D Pic(string file) { var t = new Texture2D(2, 2, TextureFormat.RGBA32, true, true) { wrapMode = TextureWrapMode.Repeat, anisoLevel = 8 }; if (!t.LoadImage(File.ReadAllBytes(file))) throw new Exception(file); return t; }
    static Material Mat(string shader, string tex, string tint, float cut, bool turn = false) { var m = new Material(Shader.Find(shader)) { enableInstancing = true }; m.SetTexture("_MainTex", Pic(dir + "/" + tex + ".png")); var bump = dir + "/" + (tex == "oaktreetop" ? "oaktreetopnrm" : tex == "oakleaves" ? "oakleavesnrm" : tex == "oakbillboard" ? "oakbillboardnrm" : tex == "spruce" ? "sprucenrm" : tex == "cutoutpine" ? (turn ? "trunknrm" : "sprucenrm") : tex == "oaktrunk" ? "oaktrunknrm" : tex == "trunk" ? "trunknrm" : "-") + ".png"; if (File.Exists(bump)) m.SetTexture("_BumpMap", Pic(bump)); else m.SetTexture("_BumpMap", Texture2D.normalTexture); m.SetColor("_Color", tint == null ? Color.white : Tint(tint)); m.SetFloat("_Cutoff", cut); m.SetFloat("_Turn", !turn ? 0 : tex == "cutoutpine" ? 1 : 2); return m; }
    class Part { public Mesh mesh; public Material mat; }
    // [kind][step] = parts, as config.py sets them up
    static Part[][][] Trees(string sh)
    {
        Part a(string m, string t, string c, float cut, bool turn = false) { return new Part { mesh = Model(m), mat = Mat(sh, t, c, cut, turn) }; }
        return new[] { new[] { new[] { a("oakTrunkLOD0", "oaktrunk", null, -1), a("oakLeavesLOD1", "oakleaves", "OAK_NEAR", .18f) }, new[] { a("oakTrunkLOD1", "oaktrunk", null, -1), a("oakLeavesLOD1", "oakleaves", "OAK_NEAR", .18f) }, new[] { a("oakTrunkLOD2", "oakbillboard", "OAK_FAR", .6f, true), a("oakLeavesLOD2", "oaktreetop", "OAK_TOP", .7f) } },
                       new[] { new[] { a("pinetrunk0", "trunk", null, -1), a("pineleaves1", "spruce", "PINE_NEAR", .5f) }, new[] { a("pinetrunk1", "trunk", null, -1), a("pineleaves1", "spruce", "PINE_NEAR", .5f) }, new[] { a("pine2", "cutoutpine", "PINE_FAR", .5f, true), a("pine2Top", "cutoutpine", "PINE_TOP", .5f) } } };
    }
    static Vector3 Size(int kind, float r) { return kind == 0 ? Vector3.one * Mathf.Lerp(1.1f, 1.95f, r) : new Vector3(Mathf.Lerp(2.8f, 4.8f, r), Mathf.Lerp(2.8f, 7, r), Mathf.Lerp(2.8f, 4.8f, r)); }
    static float Grow(System.Random q) { return Mathf.Lerp(.25f + .5f * (float)q.NextDouble(), (float)q.NextDouble(), .5f); }        // Parallax mixes noise and chance
    static void Draw(Part[] parts, List<Matrix4x4> at, Camera cam, bool shadow) { for (int i = 0; i < at.Count; i += 1023) { var m = at.GetRange(i, Math.Min(1023, at.Count - i)); foreach (var p in parts) Graphics.DrawMeshInstanced(p.mesh, 0, p.mat, m, null, shadow ? ShadowCastingMode.On : ShadowCastingMode.Off, true, 0, cam); } }
    static void Save(Camera cam, int w, int h, string file, int aa = 1)
    {
        var r = new RenderTexture(w * aa, h * aa, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear); cam.targetTexture = r; cam.Render(); var o = r; if (aa > 1) { r.filterMode = FilterMode.Bilinear; o = new RenderTexture(w, h, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear); Graphics.Blit(r, o); }
        RenderTexture.active = o; var t = new Texture2D(w, h, TextureFormat.RGBA32, false, true); t.ReadPixels(new Rect(0, 0, w, h), 0, 0); t.Apply(); File.WriteAllBytes(file, t.EncodeToPNG()); cam.targetTexture = null; RenderTexture.active = null;
    }
    public static void Bake()
    {
        var trees = Trees("Lab/Bake"); float T = (float)CanopyMesh.Tile; var cam = new GameObject("c").AddComponent<Camera>(); cam.orthographic = true; cam.orthographicSize = T / 2; cam.aspect = 1; cam.transform.position = new Vector3(T / 2, 200, T / 2); cam.transform.rotation = Quaternion.LookRotation(Vector3.down, Vector3.forward); cam.farClipPlane = 250; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Color.clear;
        for (int kind = 0; kind < 2; kind++)
        {
            var q = new System.Random(7 + kind); var at = new List<Matrix4x4>(); int n = (int)(Density * T * T);
            for (int i = 0; i < n; i++) { var p = new Vector3((float)q.NextDouble() * T, 0, (float)q.NextDouble() * T); var r = Quaternion.Euler(0, (float)q.NextDouble() * 360, 0); var s = Size(kind, Grow(q));
                for (int x = -1; x < 2; x++) for (int z = -1; z < 2; z++) { var w = p + new Vector3(x * T, 0, z * T); if (w.x > -40 && w.z > -40 && w.x < T + 40 && w.z < T + 40) at.Add(Matrix4x4.TRS(w, r, s)); } }
            foreach (var p in trees[kind][1]) p.mat.SetFloat("_Top", kind == 0 ? CanopyMesh.OakTop : CanopyMesh.PineTop); Draw(trees[kind][1], at, cam, false); Save(cam, 4096, 4096, dir + (kind == 0 ? "/broad.raw.png" : "/needle.raw.png"));
        }
        Debug.Log("LAB baked");
    }
    static int N; static float step; static float[] g; static float V(int j, int i, int k) { return g[(j * N + i) * 17 + k]; }
    static Vector3 At(int j, int i) { return new Vector3((i - N / 2) * step, V(j, i, 0), (j - N / 2) * step); }
    static Vector3 Up(int j, int i) { int a = Math.Max(i - 1, 0), b = Math.Min(i + 1, N - 1), c = Math.Max(j - 1, 0), d = Math.Min(j + 1, N - 1); return Vector3.Cross(At(d, i) - At(c, i), At(j, b) - At(j, a)).normalized; }
    static float Lerp2(float x, float z, int k) { x = x / step + N / 2; z = z / step + N / 2; int i = Mathf.Clamp((int)x, 0, N - 2), j = Mathf.Clamp((int)z, 0, N - 2); x -= i; z -= j; return Mathf.Lerp(Mathf.Lerp(V(j, i, k), V(j, i + 1, k), x), Mathf.Lerp(V(j + 1, i, k), V(j + 1, i + 1, k), x), z); }
    public static void Shoot()
    {
        QualitySettings.shadowDistance = 1500; QualitySettings.shadows = ShadowQuality.All; QualitySettings.shadowResolution = ShadowResolution.VeryHigh; QualitySettings.lodBias = 4; QualitySettings.anisotropicFiltering = AnisotropicFiltering.ForceEnable;
        var sun = new GameObject("sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 1.5f; sun.color = new Color(1, .97f, .9f); sun.shadows = LightShadows.Soft; RenderSettings.ambientMode = AmbientMode.Flat; RenderSettings.ambientLight = new Color(.55f, .6f, .68f);
        RenderSettings.fog = true; RenderSettings.fogMode = FogMode.Exponential; RenderSettings.fogDensity = 1 / 45000f; RenderSettings.fogColor = new Color(.6f, .72f, .86f); RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom;
        var cam = new GameObject("c").AddComponent<Camera>(); cam.renderingPath = RenderingPath.DeferredShading; cam.nearClipPlane = 1; cam.farClipPlane = 30000; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.45f, .62f, .85f);
        var trees = Trees("Lab/Tree"); var ground = new Material(Shader.Find("Lab/Ground")); var mat = new Material(Shader.Find("MiniSystem/Canopy"));
        foreach (var t in new[] { "_Broad:broad", "_Needle:needle", "_BroadN:broadN", "_NeedleN:needleN" }) if (File.Exists(pics + "/" + t.Split(':')[1] + ".png")) mat.SetTexture(t.Split(':')[0], Pic(pics + "/" + t.Split(':')[1] + ".png"));
        var tri = new List<int>(); for (int j = 0; j < 14; j++) for (int i = 0; i < 14; i++) { int a = j * 15 + i; tri.AddRange(new[] { a, a + 15, a + 1, a + 1, a + 15, a + 16 }); }
        string loaded = null; float[] lx = null; var stand = new List<Vector4>[2]; var turn = new List<Vector2>[2];
        foreach (var view in Environment.GetEnvironmentVariable("LAB_VIEWS").Split(','))
        {
            var v = view.Split(':');
            if (loaded != v[0])
            {
                loaded = v[0]; var b = File.ReadAllBytes(dir + "/" + v[0] + ".patch"); N = BitConverter.ToInt32(b, 0); step = BitConverter.ToSingle(b, 4); g = new float[N * N * 17]; Buffer.BlockCopy(b, 8, g, 0, g.Length * 4);
                var q = new System.Random(1); for (int k = 0; k < 2; k++) { stand[k] = new List<Vector4>(); turn[k] = new List<Vector2>(); }
                for (int j = 0; j < N - 1; j++) for (int i = 0; i < N - 1; i++) for (int e = 0; e < 5; e++)
                { float x = (i - N / 2 + (float)q.NextDouble()) * step, z = (j - N / 2 + (float)q.NextDouble()) * step; float r = Grow(q), t = (float)q.NextDouble() * 360, u = (float)q.NextDouble(); if (q.NextDouble() < Density * step * step / 5) for (int k = 0; k < 2; k++) if (Lerp2(x, z, 1 + 4 + k) > .5f) { stand[k].Add(new Vector4(x, Lerp2(x, z, 0), z, r)); turn[k].Add(new Vector2(t, u)); } }
                Debug.Log("LAB " + v[0] + ": " + stand[0].Count + " oaks, " + stand[1].Count + " pines");
            }
            float X = F(v[1]), Z = F(v[2]); var eye = new Vector3(X, Mathf.Max(0, Lerp2(X, Z, 0)) + F(v[3]), Z); cam.transform.position = eye; cam.transform.rotation = Quaternion.Euler(F(v[5]), F(v[4]), 0); cam.fieldOfView = F(v[6]); sun.transform.rotation = Quaternion.Euler(35, v.Length > 7 ? F(v[7]) : 270, 0);
            var land = new List<Mesh>(); var skin = new List<Mesh>(); int tris = 0;
            for (int J = 0; J < N - 1; J += 56) for (int I = 0; I < N - 1; I += 56)
            {
                float d = new Vector2((I + 28 - N / 2) * step - X, (J + 28 - N / 2) * step - Z).magnitude; int s = d < 3300 ? 1 : d < 6500 ? 2 : 4;
                for (int jj = J; jj < J + 56; jj += 14 * s) for (int ii = I; ii < I + 56; ii += 14 * s)
                {
                    var p = new List<Vector3>(); var n = new List<Vector3>(); var c = new List<Color>(); var up = new Vector3[225]; var uv = new Vector2[225]; var flip = new float[225]; var w = new float[225 * CanopyMesh.Values]; int o = 0;
                    for (int j = 0; j < 15; j++) for (int i = 0; i < 15; i++, o++) { int y = jj + j * s, x = ii + i * s; p.Add(At(y, x)); n.Add(Up(y, x)); c.Add(new Color(V(y, x, 1) * .92f, V(y, x, 2) * .92f, V(y, x, 3) * .92f)); up[o] = Vector3.up; uv[o] = new Vector2((x - N / 2) * step, (y - N / 2) * step) / (float)CanopyMesh.Tile; flip[o] = -1; for (int k = 0; k < CanopyMesh.Values; k++) w[o * CanopyMesh.Values + k] = k < 12 ? V(y, x, 5 + k) : 1;        // no tint in the lab }
                    var m = new Mesh(); m.SetVertices(p); m.SetNormals(n); m.SetColors(c); m.SetTriangles(tri, 0); land.Add(m);
                    fixed (float* f = w) if (d > 1500 && CanopyMesh.Any(f, s * step)) { var h = CanopyMesh.Build(p, n, up, uv, Vector3.right, flip, f, tri.ToArray(), s * step, LeafLight); skin.Add(h); tris += (int)h.GetIndexCount(0) / 3; }
                }
            }
            for (int pass = 0; pass < 2; pass++)
            {
                foreach (var m in land) Graphics.DrawMesh(m, Matrix4x4.identity, ground, 0, cam); if (pass == 0) foreach (var m in skin) Graphics.DrawMesh(m, Matrix4x4.identity, mat, 0, cam, 0, null, false, true);
                for (int k = 0; k < 2; k++)
                {
                    var at = new[] { new List<Matrix4x4>(), new List<Matrix4x4>(), new List<Matrix4x4>() };
                    for (int i = 0; i < stand[k].Count; i++) { Vector4 t = stand[k][i]; float d = Vector3.Distance(t, eye); if (pass == 0 && d > 3300 * (1 - .2f * turn[k][i].y)) continue; if (d > 15 && Vector3.Dot((Vector3)t - eye, cam.transform.forward) < -50) continue; at[d < 120 ? 0 : d < 800 ? 1 : 2].Add(Matrix4x4.TRS(t, Quaternion.Euler(0, turn[k][i].x, 0), Size(k, t.w))); }
                    for (int l = 0; l < 3; l++) Draw(trees[k][l], at[l], cam, l < 2);
                }
                Save(cam, 1600, 900, dir + "/" + string.Join("_", v) + (pass == 0 ? "_canopy.png" : "_trees.png"));
            }
            Debug.Log("LAB shot " + view + ", canopy " + skin.Count + " quads " + tris + " triangles");
        }
    }
}

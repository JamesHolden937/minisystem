// Sea ice on our Kerbin: over every terrain quad with frozen sea a sheet at sea level, cut down to floes by canopy/Ice.shader. Where and how much: kerbinMap.h, Map::ice, from the climate (../seaIce.py).
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using UnityEngine;

namespace MiniSystem
{
    public static unsafe class IceSheets
    {
        public const int Coarsest = 4; const int Count = KerbinPlants.Count, PerFrame = 12; const double Corner = 32768;       // metres: Ice.shader counts its floes from multiples of this
        class Sheet { public PQ quad; public GameObject thing; public MeshRenderer renderer; public Mesh mesh; public bool on; }
        public static Material Material; public static bool Show = true; public static int Drawn;
        static readonly Dictionary<PQ, IntPtr> used = new Dictionary<PQ, IntPtr>(); static readonly Stack<IntPtr> free = new Stack<IntPtr>(); static readonly Dictionary<PQ, Sheet> sheets = new Dictionary<PQ, Sheet>(); static readonly List<Sheet> all = new List<Sheet>();
        static readonly List<Vector3> verts = new List<Vector3>(), P = new List<Vector3>(), N = new List<Vector3>(); static readonly List<Vector4> T = new List<Vector4>(), A = new List<Vector4>(), B = new List<Vector4>(), C = new List<Vector4>(); static readonly List<int> I = new List<int>();
        static readonly float[] many = { 0, .15f, .3f, .5f, .75f, 1.05f, 1.5f, 2.2f }, few = { 0, .4f, 1 }, one = { 0 };       // metres over the sea of each layer, by distance

        /// Room for a quad's values, filled by the worker threads; the first is NaN until then and where there is no ice
        internal static float* Take(PQ quad)
        {
            if (quad.subdivision < Coarsest) return null; if (!used.TryGetValue(quad, out IntPtr p)) { p = free.Count > 0 ? free.Pop() : Marshal.AllocHGlobal(Count * 3 * sizeof(float)); used[quad] = p; }
            *(float*)p = float.NaN; return (float*)p;
        }
        internal static void Built(PQ quad)
        {
            Gone(quad); if (!used.TryGetValue(quad, out IntPtr p)) return; if (float.IsNaN(*(float*)p)) { used.Remove(quad); free.Push(p); return; }
            var s = new Sheet { quad = quad }; sheets[quad] = s; all.Add(s);
        }
        internal static void Gone(PQ quad) { if (!sheets.TryGetValue(quad, out Sheet s)) return; sheets.Remove(quad); all.Remove(s); if (s.mesh != null) UnityEngine.Object.Destroy(s.mesh); if (s.thing != null) UnityEngine.Object.Destroy(s.thing); }
        internal static void Give(PQ quad) { if (used.TryGetValue(quad, out IntPtr p)) { used.Remove(quad); free.Push(p); } }

        internal static void Update()
        {
            int made = 0, drawn = 0; if (Material == null) return;
            for (int i = all.Count - 1; i >= 0; i--)
            {
                Sheet s = all[i]; if (s.quad == null) { all.RemoveAt(i); continue; }
                bool on = Show && Canopy.Seen(s.quad); if (on && s.thing == null) { if (made >= PerFrame) continue; Make(s); made++; }
                if (s.thing != null && on != s.on) { s.on = on; s.renderer.enabled = on; } if (on) drawn++;
            }
            Drawn = drawn;
        }
        static void Make(Sheet s)
        {
            PQ q = s.quad; if (!used.TryGetValue(q, out IntPtr at)) return; float* ice = (float*)at; q.mesh.GetVertices(verts); if (verts.Count != Count) return;
            Transform planet = q.sphereRoot.transform, own = q.transform; double R = q.sphereRoot.radius, U0 = 0, V0 = 0, step = Math.PI / 2 * R / Math.Pow(2, q.subdivision) / 14; Vector3d middle = planet.InverseTransformPoint(own.position); int a = 0;
            for (int k = 1; k < 3; k++) if (Math.Abs(middle[k]) > Math.Abs(middle[a])) a = k; int b = (a + 1) % 3, c = (a + 2) % 3; double turn = Math.Sign(middle[a]), sag = step * step / R * .3;      // a flat triangle dips under the round sea: by a quarter of that at most
            Matrix4x4 to = planet.worldToLocalMatrix * own.localToWorldMatrix, back = to.inverse; Vector3 along = Vector3.zero, other = Vector3.zero; along[b] = 1; other[c] = 1; along = back.MultiplyVector(along); other = back.MultiplyVector(other);
            float[] layers = step < 60 ? many : step < 120 ? few : one; P.Clear(); N.Clear(); T.Clear(); A.Clear(); B.Clear(); C.Clear(); I.Clear();
            foreach (float high in layers)
            {
                int first = P.Count;
                for (int i = 0; i < Count; i++)
                {
                    Vector3d d = (middle + (Vector3d)to.MultiplyVector(verts[i])).normalized; double u = Math.Atan2(d[b], d[a] * turn) * R, v = Math.Atan2(d[c], d[a] * turn) * R; if (i == 0) { U0 = Math.Floor(u / Corner); V0 = Math.Floor(v / Corner); }
                    Vector3 n = back.MultiplyVector((Vector3)d).normalized, t = (along - n * Vector3.Dot(along, n)).normalized; P.Add(back.MultiplyVector((Vector3)(d * (R + .25 + sag + high) - middle))); N.Add(n); T.Add(new Vector4(t.x, t.y, t.z, Vector3.Dot(Vector3.Cross(n, t), other) < 0 ? -1 : 1));
                    A.Add(new Vector4((float)(u - U0 * Corner), (float)(v - V0 * Corner), high, 0)); B.Add(new Vector4((float)U0, (float)V0, 0, 0)); C.Add(new Vector4(ice[3 * i], ice[3 * i + 1], ice[3 * i + 2], 0));
                }
                foreach (int i in PQS.cacheIndices[0]) I.Add(first + i);
            }
            var m = new Mesh { name = "sea ice" }; m.SetVertices(P); m.SetNormals(N); m.SetTangents(T); m.SetUVs(0, A); m.SetUVs(1, B); m.SetUVs(2, C); m.SetTriangles(I, 0); m.RecalculateBounds(); m.UploadMeshData(true); s.mesh = m;
            s.thing = new GameObject("sea ice") { layer = q.gameObject.layer }; s.thing.transform.SetParent(own, false); s.thing.AddComponent<MeshFilter>().sharedMesh = m; s.renderer = s.thing.AddComponent<MeshRenderer>(); s.renderer.sharedMaterial = Material;
            s.renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; s.renderer.motionVectorGenerationMode = MotionVectorGenerationMode.Camera; s.on = true;
        }
    }
}

// The canopy's mesh over one terrain quad: thin layers one above the other, from the wood's floor to its highest top; Canopy.shader cuts each layer down to the crowns that reach it.
// No KSP in here: the game (KerbinGround.cs) and the offline test (lab/) use the same file.
using System.Collections.Generic;
using UnityEngine;

namespace MiniSystem
{
    public static unsafe class CanopyMesh
    {
        public const int Count = 225, Values = 15;                                      // kerbinMap.h: Plant
        const int Oak = 0, Pine = 1, Cover = 5, Leaf = 6, Conifer = 9, Dense = 10, Shade = 12;
        public const float OakTop = 44, PineTop = 72;                                   // highest trees (m): Parallax's model x its largest scale. The pictures' height 1 (lab/Lab.cs)
        const float Floor = .06f;                                                       // lower than any crown, and lower than their mean height, so that woods far off (small pictures, one layer) stay whole
        public static float Strength = 1;                                               // of the leaves' tint (kerbinMap.h: TREE_TINT); shader global _TreeTint
        public const double Tile = 512;                                                 // metres a picture covers
        /// Metres between vertices -> layers. Trees are placed by a mask with features of 95 m: a coarser mesh cannot carry it and gets it as a picture (step), the coarsest a picture of the density (share), the shader adds the patches
        static int Layers(double spacing) { return spacing < 100 ? 14 : spacing < 200 ? 7 : spacing < 400 ? 3 : 1; }
        static readonly List<Vector3> P = new List<Vector3>(), N = new List<Vector3>(); static readonly List<Vector4> T = new List<Vector4>(), A = new List<Vector4>(), B = new List<Vector4>(); static readonly List<Color> C = new List<Color>(); static readonly List<Vector3> S = new List<Vector3>(); static readonly List<int> I = new List<int>();

        public static bool Any(float* w, double spacing)
        {
            for (int i = 0; i < Count; i++, w += Values) if (spacing < 100 ? Mathf.Max(w[Oak], w[Pine]) > .5f : w[Dense] > .04f) return true;
            return false;
        }
        /// step > 0: the woods come as a picture (_Woods) with so many points between two vertices. uv in tiles, any origin that is a whole number; along = the direction in which u grows, flip = -1 where v grows against cross(n, along)
        public static Mesh Build(List<Vector3> p, List<Vector3> n, Vector3[] up, Vector2[] uv, Vector3 along, float[] flip, float* plant, int[] triangles, double spacing, float light, int step = 0, bool share = false)
        {
            P.Clear(); N.Clear(); T.Clear(); A.Clear(); B.Clear(); C.Clear(); S.Clear(); I.Clear(); int L = Layers(spacing); bool coarse = spacing >= 100;
            for (int k = 0; k < L; k++)
            {
                float f = L == 1 ? .42f : k == 0 ? .10f : .10f + .84f * k / (L - 1);
                for (int i = 0; i < Count; i++)
                {
                    float* w = plant + i * Values; float needle = coarse ? w[Conifer] : Mathf.Clamp01((w[Pine] - w[Oak]) * 4 + .5f); Vector3 q = Vector3.Lerp(up[i], n[i], .3f).normalized, t = (along - q * Vector3.Dot(along, q)).normalized;       // trees stand upright on a slope and take their light so
                    P.Add(p[i] + up[i] * (f * Mathf.Lerp(OakTop, PineTop, needle))); N.Add(q); T.Add(new Vector4(t.x, t.y, t.z, flip[i])); A.Add(new Vector4(uv[i].x, uv[i].y, k == 0 ? Floor : f, f));       // the lowest layer too shows crowns only: between them lies the real ground
                    B.Add(step > 0 ? new Vector4((i % 15 * step + .5f) / (14 * step + 1), (i / 15 * step + .5f) / (14 * step + 1), share ? 3 : 2, 0) : coarse ? new Vector4(w[Dense] * 1.12f, w[Conifer], 1, 0) : new Vector4(w[Oak] - .5f, w[Pine] - .5f, 0, 0)); C.Add(new Color(light * w[Leaf], light * w[Leaf + 1], light * w[Leaf + 2], 1)); S.Add(new Vector3(w[Shade], w[Shade + 1], w[Shade + 2]));
                }
                foreach (int i in triangles) I.Add(i + k * Count);
            }
            var m = new Mesh { name = "canopy" }; m.SetVertices(P); m.SetNormals(N); m.SetTangents(T); m.SetUVs(0, A); m.SetUVs(1, B); m.SetUVs(2, S); m.SetColors(C); m.SetTriangles(I, 0); m.RecalculateBounds(); return m;
        }
    }
}

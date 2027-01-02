// Where Parallax's plants stand on our Kerbin. Parallax knows only whole biomes; here every scatter named below asks our own map (KerbinPlants) at each vertex of its quad instead.
// Parallax's distribution shader already takes one "scatter allowed" value per vertex, the same for all scatters (uvs.z, allowed above 0.5): each of ours gets its own copy of that buffer.
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Parallax;
using UnityEngine;

[assembly: KSPAssembly("MiniSystemKerbinTrees", 1, 0)]
[assembly: KSPAssemblyDependency("Parallax", 1, 0)]
[assembly: KSPAssemblyDependency("MiniSystemKerbinGround", 1, 0)]

namespace MiniSystem
{
    [KSPAddon(KSPAddon.Startup.Instantly, true)]
    public class KerbinTrees : MonoBehaviour
    {
        void Start()
        {
            var h = new Harmony("MiniSystem.KerbinTrees");
            h.Patch(AccessTools.Method(typeof(ScatterData), "InitializeDistribute"), postfix: new HarmonyMethod(typeof(Trees), nameof(Trees.Place)));
            h.Patch(AccessTools.Method(typeof(ScatterData), "Cleanup"), postfix: new HarmonyMethod(typeof(Trees), nameof(Trees.Clear)));
            h.Patch(AccessTools.Method(typeof(ScatterRenderer), "Prerequisites"), postfix: new HarmonyMethod(typeof(Trees), nameof(Trees.Dry)));
            Canopy.Trees = Trees.Stand;
            h.Patch(AccessTools.Method(typeof(ScatterData), "Evaluate"), prefix: new HarmonyMethod(typeof(Trees), nameof(Trees.Tinted)), postfix: new HarmonyMethod(typeof(Trees), nameof(Trees.Plain)));
            Shader.SetGlobalFloat("_TreeTint", CanopyMesh.Strength);
            Debug.Log("[MiniSystem] Kerbin's trees follow our map");
        }
    }
    static unsafe class Trees
    {
        static readonly Dictionary<string, int> kinds = new Dictionary<string, int> {
            { "Kerbin-OakTree", KerbinPlants.Oak }, { "Kerbin-PineTree", KerbinPlants.Pine }, { "Kerbin-PalmTree", KerbinPlants.Palm }, { "Kerbin-BaobabTreeTrunk", KerbinPlants.Baobab },
            { "Kerbin-GiantBerg", KerbinPlants.Berg }, { "Kerbin-KerbinGrass", KerbinPlants.Green }, { "Kerbin-KerbinGrassTall", KerbinPlants.Green }, { "Kerbin-KerbinFern", KerbinPlants.Green }, { "Kerbin-Daisy", KerbinPlants.Green }, { "Kerbin-Roses", KerbinPlants.Green }, { "Kerbin-KerbinShrub", KerbinPlants.Green } };
        static readonly HashSet<string> ice = new HashSet<string> { "Kerbin-GiantBerg" };
        static readonly Dictionary<ScatterData, ComputeBuffer> buffers = new Dictionary<ScatterData, ComputeBuffer>(); static readonly Vector3[] values = new Vector3[KerbinPlants.Count];
        static readonly AccessTools.FieldRef<ScatterSystemQuadData, Vector3[]> uvs = AccessTools.FieldRefAccess<ScatterSystemQuadData, Vector3[]>("uvs");
        static readonly AccessTools.FieldRef<ScatterData, int> kernel = AccessTools.FieldRefAccess<ScatterData, int>("distributeKernel"); static readonly AccessTools.FieldRef<ScatterData, ComputeShader> shader = AccessTools.FieldRefAccess<ScatterData, ComputeShader>("scatterShader");

        static readonly AccessTools.FieldRef<ScatterData, ScatterSystemQuadData> parent = AccessTools.FieldRefAccess<ScatterData, ScatterSystemQuadData>("parent"); static readonly AccessTools.FieldRef<ScatterData, Scatter> scatter = AccessTools.FieldRefAccess<ScatterData, Scatter>("scatter");

        // Leaves take their land's colour (kerbinMap.h: SHADER..). Parallax can tint each plant with the ground under it (config.py: coloredByTerrain): oaks and pines get a colour buffer of their own in place of
        // the ground's, for the length of that one dispatch, as grass on the same quad takes the real one
        static readonly Dictionary<ScatterData, ComputeBuffer> tints = new Dictionary<ScatterData, ComputeBuffer>(); static readonly Color[] colours = new Color[KerbinPlants.Count];
        static void Tint(ScatterData data, float* p)
        {
            for (int i = 0; i < colours.Length; i++, p += KerbinPlants.Values) colours[i] = Color.LerpUnclamped(Color.white, new Color(p[KerbinPlants.Shade], p[KerbinPlants.Shade + 1], p[KerbinPlants.Shade + 2], 1), CanopyMesh.Strength);
            if (!tints.TryGetValue(data, out ComputeBuffer b)) tints[data] = b = new ComputeBuffer(KerbinPlants.Count, 16, ComputeBufferType.Structured);
            b.SetData(colours);
        }
        public static void Retint(float strength)          // for tools/farm: another strength, at once
        {
            CanopyMesh.Strength = strength; Shader.SetGlobalFloat("_TreeTint", strength); KerbinNative.Tint?.Invoke(strength);          // ground already built keeps its paint till the scene is loaded again
            foreach (ScatterData x in new List<ScatterData>(tints.Keys)) { float* p = KerbinPlants.Of(parent(x).quad); if (p != null) Tint(x, p); }
        }
        internal static void Tinted(ScatterData __instance, out ComputeBuffer __state)
        {
            __state = null; if (!tints.TryGetValue(__instance, out ComputeBuffer b)) return;
            ScatterSystemQuadData q = parent(__instance); __state = q.sourceColorsBuffer; q.sourceColorsBuffer = b;
        }
        internal static void Plain(ScatterData __instance, ComputeBuffer __state) { if (__state != null) parent(__instance).sourceColorsBuffer = __state; }

        internal static void Place(ScatterData __instance)
        {
            Scatter s = scatter(__instance); PQ q = parent(__instance).quad;
            if (ice.Contains(s.scatterName))
            {   // a tile one level coarser gets half the pieces, two levels a quarter: from 20 km off a field of floes looked all but empty, and filled up as one came near. Every candidate counts now, on any tile
                shader(__instance).SetInt(ParallaxScatterShaderProperties.populationMultiplierID, s.distributionParams.populationMultiplier << (q.sphereRoot.maxLevel - q.subdivision));
            }
            if (!kinds.TryGetValue(s.scatterName, out int kind)) return;
            float* p = KerbinPlants.Of(parent(__instance).quad); Vector3[] own = uvs(parent(__instance)); if (p == null || own == null || own.Length != KerbinPlants.Count) return;
            for (int i = 0; i < values.Length; i++) { values[i] = own[i]; values[i].z = own[i].z > .5f ? p[i * KerbinPlants.Values + kind] : 0; }
            if (kind <= KerbinPlants.Pine) Tint(__instance, p);
            if (!buffers.TryGetValue(__instance, out ComputeBuffer b)) buffers[__instance] = b = new ComputeBuffer(KerbinPlants.Count, 12, ComputeBufferType.Structured);
            b.SetData(values); shader(__instance).SetBuffer(kernel(__instance), ParallaxScatterShaderProperties.parentUVsBufferID, b);
        }
        // After rain EVE lays puddles, mirrors of a white sky, on all that faces straight up. The flat pictures that stand for far trees say they do, all over, and turned white: they lean a little now.
        // Every tree is turned another way, so a wood is as bright as before. The meshes are Parallax's own copies, one set for each scatter.
        const float Up = .97f;
        internal static void Dry(ScatterRenderer __instance)
        {
            Scatter s = AccessTools.FieldRefAccess<ScatterRenderer, Scatter>("scatter")(__instance); if (s == null || !s.scatterName.StartsWith("Kerbin-") || !s.scatterName.Contains("Tree")) return;
            foreach (Mesh m in new[] { __instance.meshLOD1, __instance.meshLOD2 })
            {
                if (m == null || !m.isReadable) continue; Vector3[] n = m.normals; float side = Mathf.Sqrt(1 - Up * Up);
                for (int i = 0; i < n.Length; i++)
                {
                    Vector3 a = n[i].normalized; if (a.y <= Up) continue; Vector2 to = new Vector2(a.x, a.z); to = to.magnitude > .05f ? to.normalized : new Vector2(0, 1); n[i] = new Vector3(to.x * side, Up, to.y * side);
                }
                m.normals = n;
            }
        }
        internal static bool Stand(PQ quad)
        {
            if (!ScatterComponent.scatterQuadData.TryGetValue(quad, out ScatterSystemQuadData d) || d.quadScatters == null) return false;
            foreach (ScatterData x in d.quadScatters) if (!x.cleaned && kinds.TryGetValue(scatter(x).scatterName, out int kind) && kind <= KerbinPlants.Pine) return true;
            return false;
        }
        internal static void Clear(ScatterData __instance) { if (buffers.TryGetValue(__instance, out ComputeBuffer b)) { b.Dispose(); buffers.Remove(__instance); } if (tints.TryGetValue(__instance, out b)) { b.Dispose(); tints.Remove(__instance); } }
    }
}

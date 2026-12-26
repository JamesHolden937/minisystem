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
            Canopy.Trees = Trees.Stand;
            Debug.Log("[MiniSystem] Kerbin's trees follow our map");
        }
    }
    static unsafe class Trees
    {
        static readonly Dictionary<string, int> kinds = new Dictionary<string, int> {
            { "Kerbin-OakTree", KerbinPlants.Oak }, { "Kerbin-PineTree", KerbinPlants.Pine }, { "Kerbin-PalmTree", KerbinPlants.Palm }, { "Kerbin-BaobabTreeTrunk", KerbinPlants.Baobab },
            { "Kerbin-KerbinGrass", KerbinPlants.Green }, { "Kerbin-KerbinGrassTall", KerbinPlants.Green }, { "Kerbin-KerbinFern", KerbinPlants.Green }, { "Kerbin-Daisy", KerbinPlants.Green }, { "Kerbin-Roses", KerbinPlants.Green }, { "Kerbin-KerbinShrub", KerbinPlants.Green } };
        static readonly Dictionary<ScatterData, ComputeBuffer> buffers = new Dictionary<ScatterData, ComputeBuffer>(); static readonly Vector3[] values = new Vector3[KerbinPlants.Count];
        static readonly AccessTools.FieldRef<ScatterSystemQuadData, Vector3[]> uvs = AccessTools.FieldRefAccess<ScatterSystemQuadData, Vector3[]>("uvs");
        static readonly AccessTools.FieldRef<ScatterData, int> kernel = AccessTools.FieldRefAccess<ScatterData, int>("distributeKernel"); static readonly AccessTools.FieldRef<ScatterData, ComputeShader> shader = AccessTools.FieldRefAccess<ScatterData, ComputeShader>("scatterShader");

        static readonly AccessTools.FieldRef<ScatterData, ScatterSystemQuadData> parent = AccessTools.FieldRefAccess<ScatterData, ScatterSystemQuadData>("parent"); static readonly AccessTools.FieldRef<ScatterData, Scatter> scatter = AccessTools.FieldRefAccess<ScatterData, Scatter>("scatter");

        internal static void Place(ScatterData __instance)
        {
            if (!kinds.TryGetValue(scatter(__instance).scatterName, out int kind)) return;
            float* p = KerbinPlants.Of(parent(__instance).quad); Vector3[] own = uvs(parent(__instance)); if (p == null || own == null || own.Length != KerbinPlants.Count) return;
            for (int i = 0; i < values.Length; i++) { values[i] = own[i]; values[i].z = own[i].z > .5f ? p[i * KerbinPlants.Values + kind] : 0; }
            if (!buffers.TryGetValue(__instance, out ComputeBuffer b)) buffers[__instance] = b = new ComputeBuffer(KerbinPlants.Count, 12, ComputeBufferType.Structured);
            b.SetData(values); shader(__instance).SetBuffer(kernel(__instance), ParallaxScatterShaderProperties.parentUVsBufferID, b);
        }
        internal static bool Stand(PQ quad)
        {
            if (!ScatterComponent.scatterQuadData.TryGetValue(quad, out ScatterSystemQuadData d) || d.quadScatters == null) return false;
            foreach (ScatterData x in d.quadScatters) if (!x.cleaned && kinds.TryGetValue(scatter(x).scatterName, out int kind) && kind <= KerbinPlants.Pine) return true;
            return false;
        }
        internal static void Clear(ScatterData __instance) { if (buffers.TryGetValue(__instance, out ComputeBuffer b)) { b.Dispose(); buffers.Remove(__instance); } }
    }
}

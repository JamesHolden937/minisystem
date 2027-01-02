// Puts our accumulation shader (CloudAccum.shader) in place of EVE's where it draws its volumetric clouds' reconstruction: the draw is caught as it is recorded and given a copy of EVE's material
// with our shader, so every value EVE set is ours too. EVE's screenshot pass and everything else stay as they are.
using System.Collections.Generic; using System.IO; using System.Linq; using System.Reflection; using System.Reflection.Emit; using HarmonyLib; using UnityEngine; using UnityEngine.Rendering;
[assembly: KSPAssembly("MiniSystemCloudAccum", 1, 0)]
namespace MiniSystem
{
    [KSPAddon(KSPAddon.Startup.MainMenu, true)]
    public class CloudAccum : MonoBehaviour
    {
        public static bool On = true;
        public static float Blend = .2f, Gamma = 1.25f, Spread = 1.4f;        // share of a new ray where it was shot; how far history may stray from the rays round it, in their standard deviations; radius of the smoothing where nothing is known, in blocks
        static Shader shader; static readonly Dictionary<Material, Material> ours = new Dictionary<Material, Material>();

        void Start()
        {
            string file = Path.GetFullPath(Path.Combine(KSPUtil.ApplicationRootPath, "GameData/MiniSystem/PluginData/cloudaccum.bundle")); var bundle = File.Exists(file) ? AssetBundle.LoadFromFile(file) : null;
            shader = bundle == null ? null : bundle.LoadAllAssets<Shader>()[0]; if (bundle != null) bundle.Unload(false);
            if (shader == null || !shader.isSupported) { Debug.LogError("[MiniSystem] cloud accumulation shader NOT loaded: EVE's own is used"); return; }
            var type = System.AppDomain.CurrentDomain.GetAssemblies().Select(x => x.GetType("Atmosphere.DeferredRaymarchedVolumetricCloudsRenderer")).FirstOrDefault(x => x != null);
            if (type == null) return;
            var h = new Harmony("MiniSystem.CloudAccum"); int n = 0;
            foreach (MethodInfo m in type.GetMethods(BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public | BindingFlags.DeclaredOnly))
                if (PatchProcessor.GetOriginalInstructions(m).Any(i => i.Calls(draw))) { h.Patch(m, transpiler: new HarmonyMethod(typeof(CloudAccum), nameof(Redirect))); n++; }
            if (n == 0) { Debug.LogError("[MiniSystem] cloud accumulation: EVE's draw not found, its own is used"); return; }
            Debug.Log("[MiniSystem] cloud accumulation ready");
        }

        static readonly MethodInfo draw = AccessTools.Method(typeof(CommandBuffer), "DrawRenderer", new[] { typeof(Renderer), typeof(Material), typeof(int), typeof(int) });
        static IEnumerable<CodeInstruction> Redirect(IEnumerable<CodeInstruction> code)
        {
            foreach (var i in code) { if (i.Calls(draw)) { i.opcode = OpCodes.Call; i.operand = AccessTools.Method(typeof(CloudAccum), nameof(Draw)); } yield return i; }
        }
        static void Draw(CommandBuffer commands, Renderer renderer, Material material, int submesh, int pass)
        {
            if (On && pass == 0 && material != null && material.shader.name == "Scatterer-EVE/ReconstructRaymarchedClouds") material = Ours(material);
            commands.DrawRenderer(renderer, material, submesh, pass);
        }
        static Material Ours(Material eve)
        {
            if (!ours.TryGetValue(eve, out Material m) || m == null) { ours[eve] = m = new Material(shader); Debug.Log("[MiniSystem] cloud accumulation in use"); }
            m.CopyPropertiesFromMaterial(eve);
            m.SetFloat("_AccumBlend", Blend); m.SetFloat("_AccumGamma", Gamma); m.SetFloat("_AccumSpread", Spread);
            return m;
        }
    }
}

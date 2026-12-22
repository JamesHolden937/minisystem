// CloudHaze: neutral (not reddish) horizon clouds at high Sun.
//
// Scatterer's cloud shader (Scatterer-EVE/RaymarchCloud) shows a cloud as
//     sunlit * T_sun * T_view + skylight * T_view + inscatter,   T = exp(-(betaR * pathR + betaMEx * pathM))
// so a long view ray removes blue from the cloud, and on the SIZE-times larger planet the horizon ray is long enough
// to turn white clouds peach at noon. No Scatterer or EVE key reaches this term for clouds alone: extinctionTint and
// extinctionThickness are not read by that shader, and betaR in the config also colours the sky, terrain and sunsets.
// This postfix runs right after Scatterer has written a body's cloud materials (every frame) and replaces betaR there,
// on the volumetric cloud materials only, by a blend towards a wavelength-independent value.
//   - It fades out as the Sun gets low (sunLow..sunHigh, sine of its elevation at the camera): sunsets stay red.
//   - It fades out with camera altitude (altLow..altHigh, metres): views from orbit stay as they are.
//   - strength = how far betaR moves towards the neutral value, which is grey x its green component.
//   - T_sun uses the same betaR, so cloudColor is multiplied by the ratio of the two at the layer's altitude, over the
//     sunlight's path plus nearPath metres of view ray: clouds about that far away keep their colour exactly.
// Settings: MINISYSTEM_CLOUD_HAZE nodes (GameData/MiniSystem/MiniSystemCloudHaze.cfg), one per body.
// Build: tools/cloudHaze/build.sh
using System;
using System.Collections.Generic;
using HarmonyLib;
using UnityEngine;

namespace MiniSystem
{
    public class HazeSettings
    {
        public float strength = 0.6f, grey = 0.9f, nearPath = 4000f, sunLow = 0.2f, sunHigh = 0.6f, altLow = 20000f, altHigh = 70000f;

        public void Load(ConfigNode n)
        {
            n.TryGetValue("strength", ref strength);
            n.TryGetValue("grey", ref grey);
            n.TryGetValue("sunLow", ref sunLow);
            n.TryGetValue("sunHigh", ref sunHigh);
            n.TryGetValue("altLow", ref altLow);
            n.TryGetValue("altHigh", ref altHigh);
            n.TryGetValue("nearPath", ref nearPath);
        }
    }

    [KSPAddon(KSPAddon.Startup.MainMenu, true)]
    public class CloudHaze : MonoBehaviour
    {
        public static readonly Dictionary<string, HazeSettings> Bodies = new Dictionary<string, HazeSettings>();

        void Start()
        {
            foreach (ConfigNode n in GameDatabase.Instance.GetConfigNodes("MINISYSTEM_CLOUD_HAZE"))
            {
                var s = new HazeSettings();
                s.Load(n);
                Bodies[n.GetValue("body")] = s;
            }
            bool scatterer = false;
            foreach (AssemblyLoader.LoadedAssembly a in AssemblyLoader.loadedAssemblies)
                scatterer |= a.assembly.GetName().Name.Equals("Scatterer", StringComparison.OrdinalIgnoreCase);
            if (!scatterer || Bodies.Count == 0) return;
            try { CloudHazePatch.Install(); }
            catch (Exception e) { Debug.LogError("[MiniSystem] CloudHaze not installed: " + e); }
#if TUNE
            const string key = "FarmAgent.commands";
            var all = AppDomain.CurrentDomain.GetData(key) as Dictionary<string, Func<Dictionary<string, string>, string>>;
            if (all == null) AppDomain.CurrentDomain.SetData(key, all = new Dictionary<string, Func<Dictionary<string, string>, string>>());
            all["CloudHaze.set"] = args =>
            {
                var n = new ConfigNode();
                foreach (var kv in args) n.AddValue(kv.Key, kv.Value);
                string name = args.ContainsKey("body") ? args["body"] : FlightGlobals.currentMainBody.name;
                HazeSettings s;
                if (!Bodies.TryGetValue(name, out s)) Bodies[name] = s = new HazeSettings { strength = 0f };
                s.Load(n);
                return string.Format(name + ": strength={0} grey={1} sun={2}..{3} alt={4}..{5} near={6} | {7}", s.strength, s.grey, s.sunLow, s.sunHigh, s.altLow, s.altHigh, s.nearPath, CloudHazePatch.Last);
            };
#endif
        }
    }

    // Separate class: the only one whose code names Scatterer types, so the mod still loads without Scatterer.
    static class CloudHazePatch
    {
        static readonly int BetaR = Shader.PropertyToID("betaR"), HR = Shader.PropertyToID("HR"), CloudColor = Shader.PropertyToID("cloudColor");
        struct Colours { public Color own, set; }
        static readonly Dictionary<Material, Colours> colours = new Dictionary<Material, Colours>();
#if TUNE
        public static string Last = "";
#endif

        public static void Install()
        {
            new Harmony("MiniSystem.CloudHaze").Patch(
                AccessTools.Method(typeof(Scatterer.SkyNode), "UpdateEVECloudMaterials"),
                postfix: new HarmonyMethod(typeof(CloudHazePatch), "Postfix"));
            Debug.Log("[MiniSystem] CloudHaze installed for " + string.Join(", ", new List<string>(CloudHaze.Bodies.Keys).ToArray()));
        }

        static void Postfix(Scatterer.SkyNode __instance)
        {
            CelestialBody body = __instance.prolandManager.parentCelestialBody;
            if (Time.frameCount % 600 == 0)
                foreach (Material m in new List<Material>(colours.Keys))
                    if (m == null) colours.Remove(m);     // destroyed by EVE
            HazeSettings s;
            List<Scatterer.EVECloudLayer> layers;
            if (!CloudHaze.Bodies.TryGetValue(body.name, out s)) return;
            if (!Scatterer.Scatterer.Instance.EveReflectionHandler.EVECloudLayers.TryGetValue(body.name, out layers)) return;

            Vector3d up = (Vector3d)Scatterer.Scatterer.Instance.nearCamera.transform.position - body.position;
            float altitude = (float)(up.magnitude - body.Radius);
            float sinSun = Vector3.Dot((Vector3)up.normalized, __instance.prolandManager.getDirectionToMainSun());
            float w = HighLogic.LoadedScene == GameScenes.MAINMENU ? 0f
                : s.strength * Smooth(s.sunLow, s.sunHigh, sinSun) * (1f - Smooth(s.altLow, s.altHigh, altitude));
            foreach (Scatterer.EVECloudLayer layer in layers)
            {
                Apply(layer.RaymarchedVolumetricsMaterial, layer.Altitude, s, w, sinSun);
                Apply(layer.ReflectionProbeRaymarchedVolumetricsMaterial, layer.Altitude, s, w, sinSun);
            }
#if TUNE
            if (body == FlightGlobals.currentMainBody)
            {
                Last = string.Format("alt={0:F0} sinSun={1:F3} w={2:F3}", altitude, sinSun, w);
                foreach (Scatterer.EVECloudLayer layer in layers)
                    if (layer.RaymarchedVolumetricsMaterial != null)
                        Last += string.Format(" [{0:F0} m betaR {1}]", layer.Altitude, ((Vector3)layer.RaymarchedVolumetricsMaterial.GetVector(BetaR)).ToString("F4"));
            }
#endif
        }

        static float Smooth(float a, float b, float x)
        {
            float t = Mathf.Clamp01((x - a) / (b - a));
            return t * t * (3f - 2f * t);
        }

        static void Apply(Material m, float layerAltitude, HazeSettings s, float w, float sinSun)
        {
            if (m == null) return;
            Colours c;
            Color now = m.GetColor(CloudColor);
            // EVE writes cloudColor when it (re)applies its config: anything but our own last value is a new original
            if (!colours.TryGetValue(m, out c) || now != c.set) c = new Colours { own = now, set = now };
            if (w <= 0f)
            {
                if (c.set != c.own) m.SetColor(CloudColor, c.own);
                colours.Remove(m);
                return;
            }
            Vector4 beta = m.GetVector(BetaR);          // just written by Scatterer, so always its own value
            float grey = beta.y * s.grey;
            Vector4 neutral = Vector4.Lerp(beta, new Vector4(grey, grey, grey, beta.w), w);
            float h = m.GetFloat(HR), path = h * Mathf.Exp(-layerAltitude / h) / Mathf.Max(sinSun, 0.05f) + s.nearPath;
            c.set = new Color(c.own.r * Mathf.Exp((neutral.x - beta.x) * path), c.own.g * Mathf.Exp((neutral.y - beta.y) * path),
                              c.own.b * Mathf.Exp((neutral.z - beta.z) * path), c.own.a);
            m.SetVector(BetaR, neutral);
            m.SetColor(CloudColor, c.set);
            c.set = m.GetColor(CloudColor);
            colours[m] = c;
        }
    }
}

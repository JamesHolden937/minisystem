// Farm only: how many trees can Parallax draw? Changes the pines' and oaks' density, range and limits in flight, times the frames and reads back how many trees are drawn. Driven by forestTest.py.
//   kspfarm do NAME call ForestTest.run pop=20 cover=1 cap=300000 range=10500 settle=8 secs=5
//     pop = trees tried per mesh triangle (stock: oak 3, pine 1); cover = 1: everywhere, 0: stock's noise and chance; cap = most trees drawn per kind and distance step; range in m (stock 10500)
//     flat = metres from which trees are flat pictures (0 = stock's 2450 to 2600), near = metres up to which they have full detail (stock 215 to 230)
//     pop=0 puts stock's settings back; pop=-1 no trees at all
// Built with MeshLevel.cs into the instance's GameData/FarmAgent/Plugins (tools/farm/forestTest.py build).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Reflection;
using UnityEngine;
using Parallax;

[KSPAddon(KSPAddon.Startup.MainMenu, true)]
public class ForestTest : MonoBehaviour
{
    static readonly CultureInfo C = CultureInfo.InvariantCulture;
    static float Num(Dictionary<string, string> a, string k, float d) { string v; return a.TryGetValue(k, out v) ? float.Parse(v, C) : d; }
    int stage; float began; bool timing; readonly List<float> ms = new List<float>(), gpu = new List<float>(), cpu = new List<float>(); readonly FrameTiming[] ft = new FrameTiming[1];
    readonly Dictionary<string, DistributionParams> dist = new Dictionary<string, DistributionParams>(); readonly Dictionary<string, OptimizationParams> opt = new Dictionary<string, OptimizationParams>();
    int vsync, limit;

    void Start()
    {
        DontDestroyOnLoad(gameObject);
        var all = AppDomain.CurrentDomain.GetData("FarmAgent.commands") as Dictionary<string, Func<Dictionary<string, string>, string>>;
        if (all == null) AppDomain.CurrentDomain.SetData("FarmAgent.commands", all = new Dictionary<string, Func<Dictionary<string, string>, string>>());
        all["ForestTest.run"] = Run;
    }

    static bool Tree(Scatter s) { return s.scatterName.Contains("OakTree") || s.scatterName.Contains("PineTree"); }

    string Run(Dictionary<string, string> a)
    {
        if (!HighLogic.LoadedSceneIsFlight) throw new Exception("not in flight");
        PQS pqs = FlightGlobals.currentMainBody.pqsController; var body = ConfigLoader.parallaxScatterBodies[pqs.name]; var trees = body.scatters.Values.Where(Tree).ToList();
        if (stage == 0)
        {
            int pop = (int)Num(a, "pop", 0), cap = (int)Num(a, "cap", 100000); bool cover = Num(a, "cover", 1) > 0; float range = Num(a, "range", 10500);
            foreach (var s in trees)
            {
                if (!dist.ContainsKey(s.scatterName)) { dist[s.scatterName] = s.distributionParams; opt[s.scatterName] = s.optimizationParams; }
                var d = dist[s.scatterName]; var o = opt[s.scatterName];
                if (pop < 0) d.spawnChance = 0;
                if (pop > 0) { d.populationMultiplier = pop; d.originalPopulationMultiplier = pop; float was = d.range, flat = Num(a, "flat", 0), near = Num(a, "near", 0); d.range = range;       // Parallax keeps the steps as fractions of the range
                    d.lod2.range = (flat > 0 ? flat : d.lod2.range * was) / range; d.lod1.range = (near > 0 ? near : d.lod1.range * was) / range; if (cover) { d.spawnChance = 1; d.noiseCutoff = -10; } o.maxRenderableObjectsLOD0 = 4000; o.maxRenderableObjectsLOD1 = Math.Min(cap, 60000); o.maxRenderableObjectsLOD2 = cap; }
                s.renderer.Disable(); s.distributionParams = d; s.optimizationParams = o; s.renderer.Enable();
            }
            pqs.RebuildSphere(); vsync = QualitySettings.vSyncCount; limit = Application.targetFrameRate; began = Time.realtimeSinceStartup; stage = 1; return null;
        }
        float t = Time.realtimeSinceStartup - began;
        if (stage == 1) { if (t < Num(a, "settle", 8)) return null; ms.Clear(); gpu.Clear(); cpu.Clear(); GC.Collect(); stage = 2; began = Time.realtimeSinceStartup; timing = true; return null; }
        if (t < Num(a, "secs", 5)) return null;
        timing = false; stage = 0; QualitySettings.vSyncCount = vsync; Application.targetFrameRate = limit;
        ms.RemoveRange(0, Math.Min(3, ms.Count)); var s2 = ms.OrderBy(x => x).ToList(); Func<List<float>, float> med = l => l.Count == 0 ? 0 : l.OrderBy(x => x).ElementAt(l.Count / 2);
        string drawn = "";
        foreach (var s in trees)
        {
            var r = s.renderer; var parts = new List<string>();
            for (int i = 0; i < 3; i++)
            {
                Func<string, ComputeBuffer> buf = n => (ComputeBuffer)typeof(ScatterRenderer).GetField(n + "LOD" + i, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic).GetValue(r);
                var g = new uint[5]; buf("indirectArgs").GetData(g); parts.Add(g[1] + "of" + buf("output").count + "x" + g[0] / 3 + "tris");
            }
            drawn += "\n" + s.scatterName + "=" + string.Join(",", parts.ToArray());
        }
        return string.Format(C, "frames={0}\nmedian={1:F2}\np99={2:F2}\nworst={3:F1}\ncpu={4:F2}\ngpu={5:F2}\nlevel={6}\nscreen={7}x{8}", ms.Count, med(ms), s2[(int)(s2.Count * .99f)], s2[s2.Count - 1], med(cpu), med(gpu), pqs.maxLevel, Screen.width, Screen.height) + drawn;
    }

    void Update()
    {
        if (!timing) return;
        QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1;
        ms.Add(Time.unscaledDeltaTime * 1000); FrameTimingManager.CaptureFrameTimings();
        if (FrameTimingManager.GetLatestTimings(1, ft) == 1) { if (ft[0].gpuFrameTime > 0) gpu.Add((float)ft[0].gpuFrameTime); if (ft[0].cpuFrameTime > 0) cpu.Add((float)ft[0].cpuFrameTime); }
    }
}

// Farm only: changes the Mun's terrain mesh level (quads halve in size per level) while the game runs, and times the frames. Driven by meshLevel.py.
//   kspfarm do NAME call MeshLevel.run level=11 rocks=same|scaled settle=5 secs=7      -> frame times, quads, vertex spacing under the craft
//   kspfarm do NAME call MeshLevel.fly height=600 speed=200 heading=90 | height=0       -> holds the craft that high above the ground at that speed (0 = off)
// rocks=same keeps the number of rocks per km2 at what MiniSystemMun.cfg gives; scaled lets Parallax put its fixed number on every (smaller) quad, 4x per level.
// The level comes from the terrain preset (settings.cfg, changed by the Preset nodes of MiniSystemMun.cfg), which overrides the maxLevel of the Kopernicus config.
// Build: tools/farm/meshLevel.py build. Goes into the instance's GameData/FarmAgent/Plugins (a folder of its own makes the farm take it for an unknown mod set).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using UnityEngine;

[KSPAddon(KSPAddon.Startup.MainMenu, true)]
public class MeshLevel : MonoBehaviour
{
    const int Base = 12;        // LEVEL in tools/munpqs/export.py: the level whose spawnChance MiniSystemMun.cfg sets
    static readonly CultureInfo C = CultureInfo.InvariantCulture;
    static float Num(Dictionary<string, string> a, string k, float d) { string v; return a.TryGetValue(k, out v) ? float.Parse(v, C) : d; }

    int stage; float began; bool timing; readonly List<float> ms = new List<float>(); readonly List<float> gpu = new List<float>(); readonly List<float> cpu = new List<float>();
    readonly FrameTiming[] ft = new FrameTiming[1]; float[] chance; int vsync, limit;
    float height, speed, heading;

    void Start()
    {
        DontDestroyOnLoad(gameObject);
        var all = AppDomain.CurrentDomain.GetData("FarmAgent.commands") as Dictionary<string, Func<Dictionary<string, string>, string>>;
        if (all == null) AppDomain.CurrentDomain.SetData("FarmAgent.commands", all = new Dictionary<string, Func<Dictionary<string, string>, string>>());
        all["MeshLevel.run"] = Run; all["MeshLevel.fly"] = Fly;
    }

    string Fly(Dictionary<string, string> a)
    {
        if (FlightGlobals.ActiveVessel.packed) return null;
        height = Num(a, "height", 0); speed = Num(a, "speed", 0); heading = Num(a, "heading", 90);
        var v = FlightGlobals.ActiveVessel; if (height > 0) v.SetPosition(v.transform.position + (Vector3)(v.upAxis * height), true);
        return "height=" + height;
    }

    void FixedUpdate()
    {
        if (height <= 0 || !HighLogic.LoadedSceneIsFlight) return;
        var v = FlightGlobals.ActiveVessel; if (v == null || v.packed) return;
        Vector3d up = v.upAxis, north = Vector3d.Exclude(up, v.mainBody.transform.up).normalized, east = Vector3d.Cross(up, north); double r = heading * Math.PI / 180;
        Vector3d ahead = north * Math.Cos(r) + east * Math.Sin(r), at = v.GetWorldPos3D(); double ground = 0;
        for (int i = 0; i < 4; i++) ground = Math.Max(ground, v.mainBody.pqsController.GetSurfaceHeight(v.mainBody.bodyTransform.InverseTransformDirection(at + ahead * (speed * i) - v.mainBody.position)));
        double off = ground + height - (at - v.mainBody.position).magnitude;
        v.SetWorldVelocity(v.mainBody.getRFrmVel(at) + ahead * speed + up * Math.Max(-120, Math.Min(120, off)) - Krakensbane.GetFrameVelocity());
    }

    static void Collect(PQ q, List<PQ> to) { if (q == null) return; if (q.isSubdivided && q.subNodes != null) foreach (PQ s in q.subNodes) Collect(s, to); else if (q.isActive) to.Add(q); }

    string Run(Dictionary<string, string> a)
    {
        if (!HighLogic.LoadedSceneIsFlight) throw new Exception("not in flight");
        PQS pqs = FlightGlobals.currentMainBody.pqsController; int level = (int)Num(a, "level", Base);
        if (stage == 0)
        {
            var set = Parallax.ConfigLoader.parallaxScatterBodies[pqs.name].fastScatters; if (chance == null) chance = set.Select(s => s.distributionParams.spawnChance).ToArray();
            string rocks; bool same = !a.TryGetValue("rocks", out rocks) || rocks == "same";
            for (int i = 0; i < set.Length; i++) { var p = set[i].distributionParams; p.spawnChance = chance[i] * (same ? Mathf.Pow(4, Base - level) : 1); set[i].distributionParams = p; }
            PQSCache.PresetList.GetPreset(pqs.gameObject.name).maxSubdivision = level; pqs.RebuildSphere();
            vsync = QualitySettings.vSyncCount; limit = Application.targetFrameRate; began = Time.realtimeSinceStartup; stage = 1; return null;
        }
        float t = Time.realtimeSinceStartup - began;
        if (stage == 1) { if (t < Num(a, "settle", 5)) return null; ms.Clear(); gpu.Clear(); cpu.Clear(); GC.Collect(); stage = 2; began = Time.realtimeSinceStartup; timing = true; return null; }
        if (t < Num(a, "secs", 7)) return null;
        timing = false; stage = 0; QualitySettings.vSyncCount = vsync; Application.targetFrameRate = limit;
        if (pqs.maxLevel != level) throw new Exception("level is " + pqs.maxLevel);
        var leaves = new List<PQ>(); foreach (PQ q in pqs.quads) Collect(q, leaves);
        Vector3 at = FlightGlobals.ActiveVessel.transform.position; PQ near = leaves.OrderBy(q => (q.meshRenderer.bounds.center - at).sqrMagnitude).First();
        var m = near.mesh.vertices; float gap = Vector3.Distance(m[0], m[1]);
        ms.RemoveRange(0, Math.Min(3, ms.Count)); var s2 = ms.OrderBy(x => x).ToList(); Func<List<float>, float> med = l => l.Count == 0 ? 0 : l.OrderBy(x => x).ElementAt(l.Count / 2);
        string per = string.Join(",", leaves.GroupBy(q => q.subdivision).OrderBy(g => g.Key).Select(g => g.Key + ":" + g.Count()).ToArray());
        return string.Format(C, "frames={0}\nmedian={1:F2}\nmean={2:F2}\np95={3:F2}\np99={4:F2}\nworst={5:F1}\nover16={6}\ncpu={7:F2}\ngpu={8:F2}\nquads={9}\nvisible={10}\nnearLevel={11}\nspacing={12:F1}\nperLevel={13}\nscreen={14}x{15}\nheight={16:F0}\nspeed={17:F0}",
            ms.Count, med(ms), ms.Average(), s2[(int)(s2.Count * .95f)], s2[(int)(s2.Count * .99f)], s2[s2.Count - 1], ms.Count(x => x > 16.7f), med(cpu), med(gpu), leaves.Count,
            leaves.Count(q => q.isVisible && q.meshRenderer.enabled), near.subdivision, gap, per, Screen.width, Screen.height, FlightGlobals.ActiveVessel.radarAltitude, FlightGlobals.ActiveVessel.srfSpeed);
    }

    void Update()
    {
        if (!timing) return;
        QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1;        // uncapped, or every level reads 16.7 ms
        ms.Add(Time.unscaledDeltaTime * 1000); FrameTimingManager.CaptureFrameTimings();
        if (FrameTimingManager.GetLatestTimings(1, ft) == 1) { if (ft[0].gpuFrameTime > 0) gpu.Add((float)ft[0].gpuFrameTime); if (ft[0].cpuFrameTime > 0) cpu.Add((float)ft[0].cpuFrameTime); }
    }
}

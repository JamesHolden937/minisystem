// Farm only: BurstPQS makes no finest terrain quads above 500 m/s (GetLinearSpeedLevel), nor where the craft passes more than maxQuadLenghtsPerFrame of a quad in a physics step. tools/kerbin/game/KerbinSpeed.cs lifts that on Kerbin; what does it cost? Built and run by fastTerrain.py.
//   FastTerrain.limit budget=5               ms of a frame that terrain may take before KerbinSpeed.cs lowers the detail; 0 = always too slow: BurstPQS's own rule
//   FastTerrain.time secs=10 cap=0           frame times, time inside BurstPQS's update, quads built by level; cap=0 lifts the frame cap meanwhile
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using UnityEngine;

[KSPAddon(KSPAddon.Startup.MainMenu, true)]
public class FastTerrain : MonoBehaviour
{
    static readonly CultureInfo C = CultureInfo.InvariantCulture; static readonly System.Diagnostics.Stopwatch watch = new System.Diagnostics.Stopwatch(); static readonly SortedDictionary<int, int> built = new SortedDictionary<int, int>(); static int now, mostBuilt;
    static float Num(Dictionary<string, string> a, string k, float d) { string v; return a.TryGetValue(k, out v) ? float.Parse(v, C) : d; }
    void Start()
    {
        DontDestroyOnLoad(gameObject); var all = AppDomain.CurrentDomain.GetData("FarmAgent.commands") as Dictionary<string, Func<Dictionary<string, string>, string>>; if (all == null) AppDomain.CurrentDomain.SetData("FarmAgent.commands", all = new Dictionary<string, Func<Dictionary<string, string>, string>>());
        var h = new Harmony("FastTerrain"); var t = AccessTools.TypeByName("BurstPQS.BatchPQS");
        h.Patch(AccessTools.Method(t, "UpdateQuads"), prefix: new HarmonyMethod(typeof(FastTerrain), nameof(Before)), postfix: new HarmonyMethod(typeof(FastTerrain), nameof(After)));
        h.Patch(AccessTools.Method(typeof(MiniSystem.PQSMod_KerbinGround), "OnQuadBuilt"), prefix: new HarmonyMethod(typeof(FastTerrain), nameof(Built)));
        all["FastTerrain.limit"] = a => { MiniSystem.KerbinSpeed.Budget = Num(a, "budget", 5); CheatOptions.IgnoreMaxTemperature = CheatOptions.NoCrashDamage = CheatOptions.UnbreakableJoints = true; return "budget=" + MiniSystem.KerbinSpeed.Budget.ToString(C) + " share=" + MiniSystem.KerbinSpeed.Share.ToString(C); };
        all["FastTerrain.time"] = Measure;
    }
    static void Built(PQ quad) { int n; built.TryGetValue(quad.subdivision, out n); built[quad.subdivision] = n + 1; now++; }
    static void Before() { watch.Start(); } static void After() { watch.Stop(); }
    float end; int cap, sync, first; readonly List<double> frames = new List<double>(), inside = new List<double>();
    void Update() { if (end == 0) { watch.Reset(); now = 0; } }
    string Measure(Dictionary<string, string> a)
    {
        if (end == 0) { end = Time.realtimeSinceStartup + Num(a, "secs", 10); frames.Clear(); inside.Clear(); built.Clear(); mostBuilt = 0; first = 3; cap = Application.targetFrameRate; sync = QualitySettings.vSyncCount; if (Num(a, "cap", 0) == 0) { Application.targetFrameRate = -1; QualitySettings.vSyncCount = 0; } }
        if (first-- <= 0) { frames.Add(Time.unscaledDeltaTime * 1000); inside.Add(watch.Elapsed.TotalMilliseconds); mostBuilt = Math.Max(mostBuilt, now); } watch.Reset(); now = 0;
        if (Time.realtimeSinceStartup < end) return null; end = 0; Application.targetFrameRate = cap; QualitySettings.vSyncCount = sync; frames.Sort(); inside.Sort(); Func<List<double>, double, string> P = (l, q) => l[Math.Min(l.Count - 1, (int)(l.Count * q))].ToString("F1", C);
        return "frames=" + frames.Count + " frame ms median=" + P(frames, .5) + " 99%=" + P(frames, .99) + " 99.9%=" + P(frames, .999) + " worst=" + P(frames, 1) + " over16.7=" + frames.Count(x => x > 16.7) + " | terrain ms median=" + P(inside, .5) + " 99%=" + P(inside, .99) + " worst=" + P(inside, 1) + " | share=" + MiniSystem.KerbinSpeed.Share.ToString("F3", C) + " speed=" + FlightGlobals.ActiveVessel.srfSpeed.ToString("F0", C) + " mostBuiltInAFrame=" + mostBuilt + " built " + string.Join(" ", built.Select(x => "L" + x.Key + "=" + x.Value).ToArray());
    }
}

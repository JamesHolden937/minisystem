// Full terrain detail at speed, on Kerbin. BurstPQS builds every quad it wants within the frame and guards itself with fixed rules: no finest quads above 500 m/s, a level less at every doubling. Parallax
// plants trees on the finest quads only, so woods lost their trees there. Measured (tools/farm/fastTerrain.py): at 2200 m/s all of it takes 0.1 ms a frame, 2 ms at worst.
// So here the limit follows what the terrain really takes: full detail up to 2900 m/s, less as soon as it takes too long, down to the mod's own rule, and back up when it is calm.
using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
using HarmonyLib;
using UnityEngine;

namespace MiniSystem
{
    [KSPAddon(KSPAddon.Startup.Instantly, true)]
    public class KerbinSpeed : MonoBehaviour
    {
        // BurstPQS allows a level while the craft passes less than this share of one of its quads in a physics step (.02 s; finest quad: 575 m)
        public const float Most = .1f, Least = 500 * .02f / 575;       // 2900 m/s; 500 m/s, as the mod has it
        public static float Budget = 5, Share = Most;                  // ms of a frame that the terrain may take
        const float Calm = 3;                                          // seconds without a slow frame before it tries more
        static readonly System.Diagnostics.Stopwatch watch = new System.Diagnostics.Stopwatch(); static float slow; static int found;

        void Start()
        {
            var type = AccessTools.TypeByName("BurstPQS.BatchPQS"); MethodInfo targets = type == null ? null : AccessTools.Method(type, "ScheduleSubdivisionTargets"), update = type == null ? null : AccessTools.Method(type, "UpdateQuads");
            if (targets != null && update != null)
            {
                var h = new Harmony("MiniSystem.KerbinSpeed"); h.Patch(targets, transpiler: new HarmonyMethod(typeof(KerbinSpeed), nameof(Limits)));
                if (found == 2) h.Patch(update, prefix: new HarmonyMethod(typeof(KerbinSpeed), nameof(Before)), postfix: new HarmonyMethod(typeof(KerbinSpeed), nameof(After))); else h.UnpatchAll("MiniSystem.KerbinSpeed");
            }
            if (found == 2) Debug.Log("[MiniSystem] Kerbin keeps full terrain detail at speed"); else Debug.LogWarning("[MiniSystem] BurstPQS has changed: above 500 m/s Kerbin's woods are canopy only");
        }
        static bool Ours { get { return HighLogic.LoadedSceneIsFlight && FlightGlobals.currentMainBody != null && FlightGlobals.currentMainBody.isHomeWorld; } }
        static bool Fixed(bool was) { return was && !Ours; }
        static float Passed(float was) { return Ours ? Share : was; }
        static IEnumerable<CodeInstruction> Limits(IEnumerable<CodeInstruction> code)
        {
            foreach (var i in code)
            {
                string name = i.opcode == OpCodes.Stfld && i.operand is FieldInfo f ? f.Name : null, ours = name == "limitSpeed" ? nameof(Fixed) : name == "maxQuadLengthsPerFrame" ? nameof(Passed) : null;
                if (ours != null) { found++; yield return new CodeInstruction(OpCodes.Call, AccessTools.Method(typeof(KerbinSpeed), ours)); }
                yield return i;
            }
        }
        static void Before() { watch.Restart(); }
        static void After()
        {
            if (!Ours) { Share = Most; return; }
            float now = Time.unscaledTime;
            if (watch.Elapsed.TotalMilliseconds > Budget) { if (now - slow < 1) Share = Mathf.Max(Least, Share * .7f); slow = now; }        // one slow frame is chance (a load, the garbage collector), two within a second are not
            else if (Share < Most && now - slow > Calm) { Share = Mathf.Min(Most, Share * 1.25f); slow = now - Calm + 1; }                  // a step a second
        }
    }
}

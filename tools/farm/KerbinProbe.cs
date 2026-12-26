// Farm only: looks into and turns knobs of the drawn Kerbin while the game runs (kerbinDlss.py, kerbinGrass.py).
//   KerbinProbe.aa mode=10 scale=50        anti-aliasing mode (0 off, 2 SMAA, 3 TAA, 10 DLSS 4.5) and render scale in %
//   KerbinProbe.motion canopy=object|camera|none      how the canopy's sheets write motion vectors, new ones too; empty = leave them as they are
//   KerbinProbe.colour radius=1500         median colour of the terrain mesh round the craft
//   KerbinProbe.planet on=1 debug=0        our planet motion (tools/planetMotion) on or off; debug=1 paints the pixels it covers
//   KerbinProbe.grab file=/abs/x frames=8  the motion and depth that DLSS or TAA is given, frame by frame: x.0.motion .. (float RG, y as in the texture) and x.0.depth (float); prints their size
//   KerbinProbe.world                      metres a frame that planet, nearest terrain quad, camera and craft move in Unity's world, over 40 frames
//   KerbinProbe.trees                      mip bias, filter and size of the pictures on trees and canopy, how many trees are drawn
//   KerbinProbe.hop lat=-.1 lon=-75 height=250 speed=0 heading=270     puts the craft there and holds it that high above the ground, moving at that speed; height=0 lets go
// Built into the instance's GameData/FarmAgent/Plugins (kerbinWest.py build).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Reflection;
using UnityEngine;

[KSPAddon(KSPAddon.Startup.MainMenu, true)]
public class KerbinProbe : MonoBehaviour
{
    static readonly CultureInfo C = CultureInfo.InvariantCulture; string canopy = "";
    static float Num(Dictionary<string, string> a, string k, float d) { string v; return a.TryGetValue(k, out v) ? float.Parse(v, C) : d; }
    static string Text(Dictionary<string, string> a, string k) { string v; return a.TryGetValue(k, out v) ? v : ""; }
    void Start()
    {
        DontDestroyOnLoad(gameObject);
        var all = AppDomain.CurrentDomain.GetData("FarmAgent.commands") as Dictionary<string, Func<Dictionary<string, string>, string>>;
        if (all == null) AppDomain.CurrentDomain.SetData("FarmAgent.commands", all = new Dictionary<string, Func<Dictionary<string, string>, string>>());
        all["KerbinProbe.aa"] = AA; all["KerbinProbe.motion"] = a => { canopy = Text(a, "canopy"); return "canopy=" + canopy; }; all["KerbinProbe.colour"] = Colour; all["KerbinProbe.trees"] = Trees; all["KerbinProbe.hop"] = Hop; all["KerbinProbe.world"] = World; all["KerbinProbe.grab"] = Grab;
        all["KerbinProbe.planet"] = a => { var t = AppDomain.CurrentDomain.GetAssemblies().Select(x => x.GetType("MiniSystem.PlanetMotion")).First(x => x != null); t.GetField("On").SetValue(null, Num(a, "on", 1) > 0); t.GetField("Debug_").SetValue(null, Num(a, "debug", 0) > 0); return "on=" + t.GetField("On").GetValue(null); };
    }
    double height, speed, heading; bool moving; Vector3d spot;       // spot: direction from the planet's middle, in the planet's own frame
    string Hop(Dictionary<string, string> a)
    {
        var v = FlightGlobals.ActiveVessel; if (v == null || v.packed) return null; moving = false; height = Num(a, "height", 0); speed = Num(a, "speed", 0); heading = Num(a, "heading", 270) * Math.PI / 180;
        if (a.ContainsKey("lat")) spot = v.mainBody.GetRelSurfaceNVector(Num(a, "lat", 0), Num(a, "lon", 0)); return "height=" + height.ToString(C);
    }
    void FixedUpdate()
    {
        if (height <= 0 || !HighLogic.LoadedSceneIsFlight) return; var v = FlightGlobals.ActiveVessel; if (v == null || v.packed) return; var b = v.mainBody;
        if (speed > 0)
        {   // real motion: a velocity, not a new place, so that frames between physics steps are drawn as in a flight
            Vector3d up = v.upAxis, north = Vector3d.Exclude(up, b.transform.up).normalized, east = Vector3d.Cross(up, north), pos = v.GetWorldPos3D(), ahead = north * Math.Cos(heading) + east * Math.Sin(heading); double low = 0;
            for (int i = 0; i < 4; i++) low = Math.Max(low, b.pqsController.GetSurfaceHeight(b.bodyTransform.InverseTransformDirection(pos + ahead * (speed * i) - b.position)));
            if (!moving) { moving = true; v.SetPosition(b.GetWorldSurfacePosition(Math.Asin(spot.y) * 180 / Math.PI, Math.Atan2(spot.z, spot.x) * 180 / Math.PI, Math.Max(low - b.Radius, 0) + height), true); return; }
            v.SetWorldVelocity((b.inverseRotation ? Vector3d.zero : b.getRFrmVel(pos)) + ahead * speed + up * Math.Max(-120, Math.Min(120, low + height - (pos - b.position).magnitude)) - Krakensbane.GetFrameVelocity()); return;
        }
        double lat = Math.Asin(spot.y) * 180 / Math.PI, lon = Math.Atan2(spot.z, spot.x) * 180 / Math.PI, ground = Math.Max(0, b.pqsController.GetSurfaceHeight(spot) - b.Radius);
        Vector3d at = b.GetWorldSurfacePosition(lat, lon, ground + height); v.SetPosition(at, true); v.SetWorldVelocity((b.inverseRotation ? Vector3d.zero : b.getRFrmVel(at)) - Krakensbane.GetFrameVelocity());
    }
    string grabbed; bool grabbing;
    string Grab(Dictionary<string, string> a) { if (grabbing) { if (grabbed == null) return null; grabbing = false; return grabbed; } grabbing = true; grabbed = null; StartCoroutine(Grabbing(Text(a, "file"), (int)Num(a, "frames", 8))); return null; }
    System.Collections.IEnumerator Grabbing(string file, int frames)
    {
        string said = "";
        for (int i = 0; i < frames; i++)
        {
            yield return new WaitForEndOfFrame(); var all = Resources.FindObjectsOfTypeAll<RenderTexture>();
            foreach (string what in new[] { "motion", "depth" })
            {
                var t = all.FirstOrDefault(x => x.name == "Temporal AA " + what && x.IsCreated()); if (t == null) { grabbed = "no " + what; yield break; }
                var old = RenderTexture.active; RenderTexture.active = t; var p = new Texture2D(t.width, t.height, what == "motion" ? TextureFormat.RGHalf : TextureFormat.RFloat, false, true); p.ReadPixels(new Rect(0, 0, t.width, t.height), 0, 0, false); RenderTexture.active = old;
                byte[] raw = p.GetRawTextureData(); Destroy(p); try { System.IO.File.WriteAllBytes("Z:" + file + "." + i + "." + what, raw); } catch (Exception e) { grabbed = e.Message; }
                if (grabbed != null) yield break; if (i == 0) said += what + " " + t.width + " " + t.height + " ";
            }
        }
        grabbed = said;
    }
    int seen; string track; Vector3d planet0; Vector3 quad0, eye0, craft0; PQ near;
    string World(Dictionary<string, string> a)
    {
        var v = FlightGlobals.ActiveVessel; Vector3 eye = FlightCamera.fetch.mainCamera.transform.position; Vector3d planet = v.mainBody.position;
        if (seen == 0) { var all = new List<PQ>(); foreach (PQ q in v.mainBody.pqsController.quads) Collect(q, all); near = all.OrderBy(q => (q.transform.position - v.transform.position).sqrMagnitude).First(); track = "planet quad camera craft; krakensbane " + Krakensbane.GetFrameVelocity().magnitude.ToString("F0", C) + "\n"; }
        else track += string.Format(C, "{0:F3} {1:F3} {2:F3} {3:F3}\n", (planet - planet0).magnitude, (near.transform.position - quad0).magnitude, (eye - eye0).magnitude, (v.transform.position - craft0).magnitude);
        planet0 = planet; quad0 = near.transform.position; eye0 = eye; craft0 = v.transform.position; if (seen++ < 20) return null; seen = 0; return track;
    }
    static string AA(Dictionary<string, string> a)
    {
        typeof(GameSettings).GetField("ANTI_ALIASING_MODE").SetValue(null, (int)Num(a, "mode", 10)); typeof(GameSettings).GetField("SUPERSAMPLING").SetValue(null, (int)Num(a, "scale", 50));
        typeof(GameSettings).Assembly.GetType("KSP.Retooled.Rendering.AntiAliasing").GetMethod("Apply").Invoke(null, null); return "mode=" + typeof(GameSettings).GetField("ANTI_ALIASING_MODE").GetValue(null) + " screen=" + Screen.width + "x" + Screen.height;
    }
    void LateUpdate()
    {
        if (canopy == "" || Time.frameCount % 5 != 0) return;
        var mode = canopy == "camera" ? MotionVectorGenerationMode.Camera : canopy == "none" ? MotionVectorGenerationMode.ForceNoMotion : MotionVectorGenerationMode.Object;
        foreach (var r in FindObjectsOfType<MeshRenderer>()) if (r.name == "canopy") r.motionVectorGenerationMode = mode;
    }
    static void Collect(PQ q, List<PQ> to) { if (q == null) return; if (q.isSubdivided && q.subNodes != null) foreach (PQ s in q.subNodes) Collect(s, to); else if (q.isActive) to.Add(q); }
    static string Colour(Dictionary<string, string> a)
    {
        var v = FlightGlobals.ActiveVessel; var all = new List<PQ>(); foreach (PQ q in v.mainBody.pqsController.quads) Collect(q, all); float far = Num(a, "radius", 1500); var c = new List<Color>();
        foreach (var q in all) if (q.mesh != null && (q.transform.position - v.transform.position).magnitude < far) c.AddRange(q.mesh.colors);
        if (c.Count == 0) return "n=0"; Func<Func<Color, float>, float> med = f => c.Select(f).OrderBy(x => x).ElementAt(c.Count / 2);
        return string.Format(C, "n={0}\nr={1:F3}\ng={2:F3}\nb={3:F3}", c.Count, med(x => x.r), med(x => x.g), med(x => x.b));
    }
    static string Of(string what, Material m, string[] names) { return string.Join("\n", names.Where(m.HasProperty).Select(n => { var t = m.GetTexture(n); return t == null ? what + n + "=null" : string.Format(C, "{0}{1}={2}px,mips{3},bias{4:F2},{5},aniso{6}", what, n, t.width, t.mipmapCount, t.mipMapBias, t.filterMode, t.anisoLevel); }).ToArray()); }
    static string Trees(Dictionary<string, string> a)
    {
        var o = new List<string>(); var body = Parallax.ConfigLoader.parallaxScatterBodies[FlightGlobals.currentMainBody.pqsController.name];
        foreach (var s in body.scatters.Values.Where(x => x.scatterName.Contains("Tree") || x.scatterName.Contains("Grass"))) for (int i = 0; i < 3; i++)
        {
            var m = (Material)typeof(Parallax.ScatterRenderer).GetField("instancedMaterialLOD" + i, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic).GetValue(s.renderer); if (m == null) continue;
            var g = new uint[5]; ((ComputeBuffer)typeof(Parallax.ScatterRenderer).GetField("indirectArgsLOD" + i, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic).GetValue(s.renderer)).GetData(g); o.Add(s.scatterName + i + "drawn=" + g[1]); o.Add(Of(s.scatterName + i, m, new[] { "_MainTex" }));
        }
        var sheets = FindObjectsOfType<MeshRenderer>().Where(x => x.name == "canopy").ToList(); o.Add("sheets=" + sheets.Count(x => x.enabled) + " mode=" + (sheets.Count > 0 ? sheets[0].motionVectorGenerationMode.ToString() : "-"));
        if (sheets.Count > 0) o.Add(Of("canopy", sheets[0].sharedMaterial, new[] { "_Broad", "_Needle", "_BroadN", "_NeedleN" })); return string.Join("\n", o.ToArray());
    }
}

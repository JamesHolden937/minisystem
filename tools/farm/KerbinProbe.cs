// Farm only: looks into and turns knobs of the drawn Kerbin while the game runs (kerbinDlss.py, kerbinGrass.py).
//   KerbinProbe.aa mode=10 scale=50        anti-aliasing mode (0 off, 2 SMAA, 3 TAA, 10 DLSS 4.5) and render scale in %
//   KerbinProbe.rays up=x16                 EVE's upscaling of the volumetric clouds: x1 all rays every frame, x9 its default, x16 a 16th of them
//   KerbinProbe.motion canopy=object|camera|none      how the canopy's sheets write motion vectors, new ones too; empty = leave them as they are
//   KerbinProbe.colour radius=1500         median colour of the terrain mesh round the craft
//   KerbinProbe.planet on=1 debug=0        our planet motion (tools/planetMotion) on or off; debug=1 paints the pixels it covers
//   KerbinProbe.grab file=/abs/x frames=8  the motion and depth that DLSS or TAA is given, frame by frame: x.0.motion .. (float RG, y as in the texture) and x.0.depth (float); prints their size
//                                         spin=.2 tilt= zoom=: degrees (share of the distance) a frame that map view's camera moves meanwhile; the same for film
//   KerbinProbe.world                      metres a frame that planet, nearest terrain quad, camera and craft move in Unity's world, over 40 frames
//   KerbinProbe.trees                      mip bias, filter and size of the pictures on trees and canopy, how many trees are drawn
//   KerbinProbe.cover secs=20 range=2200   frame by frame: terrain quads with wood in view and nearer than that (the canopy has given way there), and how many of them carry no trees: holes in the woods
//   KerbinProbe.regrow range=2200          the holes that cover counts: what each quad still carries; then Parallax places oak and pine there again, and it says how many holes that closes
//   KerbinProbe.stand range=2200 cutoff= steep=     places oak and pine again with these filters of Parallax's (noise cutoff, steepPower; empty = leave) and counts the trees against what our map wants
//   KerbinProbe.far canopy=1 range=3300      canopy shown or not, and how far single trees stand: canopy=0 range=6000 shows what the canopy should look like
//   KerbinProbe.hop lat=-.1 lon=-75 height=250 speed=0 heading=270     puts the craft there and holds it that high above the ground, moving at that speed; height=0 lets go
//   KerbinProbe.differ range=3000          triangle by triangle: trees standing against trees the canopy shows, by slope, height and kind; the tiles that differ most, with their place
//   KerbinProbe.tint s=1                   strength of the leaves' land colours (0: one colour a kind, as before)
//   KerbinProbe.wet level=1                soaks (or dries) all ground, trees and craft, as after long rain (EVE's wet surfaces); it dries slowly from there. set=scenerySmoothness value=.2 instead turns a number of its shader (terrain-, scenery-, craftSmoothness and -Diffuse)
//   KerbinProbe.shader file=/..bundle      takes canopy and ice shaders from another build of canopy.bundle, without a restart
//   KerbinProbe.sheets                     canopy and ice sheets drawn
//   KerbinProbe.scaled (on the title screen: the planet there) set=_X value=1 on= off= scan=1|0 map=/path/Color.dds      the numbers of the orbit map's material; sets one, or switches a keyword
//   KerbinProbe.map from=120 pitch=0 distance=1200 ambient=    map view or tracking station: Kerbin seen from that angle off the Sun (180 = all night)
//   KerbinProbe.layers hide= show=         what is drawn now, by shader, with the state of terrain and ocean; hides or shows all whose name or shader contains that
//   KerbinProbe.tilt ny=.9                 leans the normals of Kerbin's simple and flat trees that point straighter up than that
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
        all["KerbinProbe.aa"] = AA; all["KerbinProbe.rays"] = Rays; all["KerbinProbe.film"] = Film; all["KerbinProbe.gaps"] = Gaps; all["KerbinProbe.turns"] = Turns; all["KerbinProbe.site"] = Site; all["KerbinProbe.motion"] = a => { canopy = Text(a, "canopy"); return "canopy=" + canopy; }; all["KerbinProbe.colour"] = Colour; all["KerbinProbe.trees"] = Trees; all["KerbinProbe.hop"] = Hop; all["KerbinProbe.world"] = World; all["KerbinProbe.grab"] = Grab; all["KerbinProbe.cover"] = Cover; all["KerbinProbe.regrow"] = Regrow; all["KerbinProbe.stand"] = Stand; all["KerbinProbe.far"] = Far; all["KerbinProbe.differ"] = Differ; all["KerbinProbe.wet"] = Wet; all["KerbinProbe.tilt"] = Tilt; all["KerbinProbe.shader"] = Shade; all["KerbinProbe.layers"] = Layers; all["KerbinProbe.scaled"] = Scaled; all["KerbinProbe.title"] = Title; all["KerbinProbe.tint"] = a => { var t = AppDomain.CurrentDomain.GetAssemblies().Select(x => x.GetType("MiniSystem.Trees")).First(x => x != null); t.GetMethod("Retint").Invoke(null, new object[] { Num(a, "s", 1) }); return "tint=" + Num(a, "s", 1).ToString(C); }; all["KerbinProbe.map"] = Map; all["KerbinProbe.sheets"] = a => "canopy=" + MiniSystem.Canopy.Drawn + " ice=" + MiniSystem.IceSheets.Drawn;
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
            Vector3d up = v.upAxis, north = Vector3d.Exclude(up, b.transform.up).normalized, east = Vector3d.Cross(up, north), pos = v.GetWorldPos3D(), ahead = north * Math.Cos(heading) + east * Math.Sin(heading); double low = b.Radius;
            for (int i = 0; i < 4; i++) low = Math.Max(low, b.pqsController.GetSurfaceHeight(b.bodyTransform.InverseTransformDirection(pos + ahead * (speed * i) - b.position)));
            if (!moving) { moving = true; v.SetPosition(b.GetWorldSurfacePosition(Math.Asin(spot.y) * 180 / Math.PI, Math.Atan2(spot.z, spot.x) * 180 / Math.PI, Math.Max(low - b.Radius, 0) + height), true); return; }
            v.SetWorldVelocity((b.inverseRotation ? Vector3d.zero : b.getRFrmVel(pos)) + ahead * speed + up * Math.Max(-120, Math.Min(120, low + height - (pos - b.position).magnitude)) - Krakensbane.GetFrameVelocity()); return;
        }
        double lat = Math.Asin(spot.y) * 180 / Math.PI, lon = Math.Atan2(spot.z, spot.x) * 180 / Math.PI, ground = Math.Max(0, b.pqsController.GetSurfaceHeight(spot) - b.Radius);
        Vector3d at = b.GetWorldSurfacePosition(lat, lon, ground + height); v.SetPosition(at, true); v.SetWorldVelocity((b.inverseRotation ? Vector3d.zero : b.getRFrmVel(at)) - Krakensbane.GetFrameVelocity());
    }
    string grabbed; bool grabbing;
    string Grab(Dictionary<string, string> a) { if (grabbing) { if (grabbed == null) return null; grabbing = false; return grabbed; } grabbing = true; grabbed = null; Move(a); StartCoroutine(Grabbing(Text(a, "file"), (int)Num(a, "frames", 8))); return null; }
    // map view's camera, moved the same way in every frame of a film or a grab: spin= tilt= degrees, zoom= share of the distance
    float spin, tilt, zoom; void Move(Dictionary<string, string> a) { spin = Num(a, "spin", 0) * Mathf.Deg2Rad; tilt = Num(a, "tilt", 0) * Mathf.Deg2Rad; zoom = Num(a, "zoom", 0); }
    void Update() { if ((grabbing || filming) && PlanetariumCamera.fetch != null && (spin != 0 || tilt != 0 || zoom != 0)) { var c = PlanetariumCamera.fetch; c.camHdg += spin; c.camPitch += tilt; if (zoom != 0) c.SetDistance(c.Distance * (1 + zoom)); } }
    System.Collections.IEnumerator Grabbing(string file, int frames)
    {
        string said = "";
        for (int i = 0; i < 20; i++) yield return null;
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
    float coverEnd; int frames, holed, quads, covered, bare, worst; double slowest; readonly SortedDictionary<string, int> kindsOfHole = new SortedDictionary<string, int>(); readonly Dictionary<int, int> levels = new Dictionary<int, int>(); readonly Dictionary<PQ, int> open = new Dictionary<PQ, int>(); int longest;
    unsafe string Cover(Dictionary<string, string> a)
    {
        var v = FlightGlobals.ActiveVessel; var pqs = v.mainBody.pqsController; float range = Num(a, "range", 2200);
        if (coverEnd == 0) { coverEnd = Time.time + Num(a, "secs", 20); frames = holed = quads = covered = bare = worst = longest = 0; slowest = 0; kindsOfHole.Clear(); levels.Clear(); open.Clear(); }
        var all = new List<PQ>(); foreach (PQ q in pqs.quads) Collect(q, all); Vector3 eye = FlightCamera.fetch.mainCamera.transform.position; int now = 0; var seen = new HashSet<PQ>();
        foreach (var q in all)
        {
            float far = (q.transform.position - eye).magnitude, wide = (float)(Math.PI / 2 * pqs.radius / Math.Pow(2, q.subdivision)); if (!q.isVisible || !q.meshRenderer.isVisible || far > range) continue;
            float* p = MiniSystem.KerbinPlants.Of(q); int wood = 0; if (p != null) for (int i = 0; i < MiniSystem.KerbinPlants.Count; i++) if (Math.Max(p[i * MiniSystem.KerbinPlants.Values + MiniSystem.KerbinPlants.Oak], p[i * MiniSystem.KerbinPlants.Values + MiniSystem.KerbinPlants.Pine]) > .5f) wood++;
            if (p != null && wood < 30) continue; int n; levels.TryGetValue(q.subdivision, out n); levels[q.subdivision] = n + 1; quads++;
            Parallax.ScatterSystemQuadData d; bool trees = Parallax.ScatterComponent.scatterQuadData.TryGetValue(q, out d) && d.quadScatters.Any(x => !x.cleaned && (x.scatter.scatterName == "Kerbin-OakTree" || x.scatter.scatterName == "Kerbin-PineTree"));
            if (trees) continue; if (MiniSystem.Canopy.Covers(q)) { covered++; continue; } now++; bare++; seen.Add(q); open.TryGetValue(q, out n); open[q] = n + 1; longest = Math.Max(longest, n + 1);
            string k = "L" + q.subdivision + (p == null ? ",noplants" : "") + (d == null ? ",noquad" : ",scatters" + d.quadScatters.Count) + "," + (int)(far / 500) * 500 + "m"; kindsOfHole.TryGetValue(k, out n); kindsOfHole[k] = n + 1;
        }
        foreach (var q in open.Keys.ToList()) if (!seen.Contains(q)) open.Remove(q);
        frames++; if (now > 0) holed++; worst = Math.Max(worst, now); slowest = Math.Max(slowest, Time.unscaledDeltaTime);
        if (Time.time < coverEnd) return null; coverEnd = 0;
        return string.Format(C, "frames={0} withHoles={1} woodQuads={2} canopyInstead={11} bare={3} worstFrame={4} longestHole={5}frames slowest={6:F0}ms speed={7:F0} maxLevel={8}\nlevels {9}\nholes {10}", frames, holed, quads, bare, worst, longest, slowest * 1000, v.srfSpeed, pqs.maxLevel, string.Join(" ", levels.OrderBy(x => x.Key).Select(x => "L" + x.Key + "=" + x.Value).ToArray()), string.Join(" ", kindsOfHole.Select(x => x.Key + "=" + x.Value).ToArray()), covered);
    }
    List<Parallax.ScatterSystemQuadData> patient; int since; string before;
    static bool Tree(Parallax.ScatterData x) { return x.scatter.scatterName == "Kerbin-OakTree" || x.scatter.scatterName == "Kerbin-PineTree"; }
    static int Real(Parallax.ScatterData x) { return (int)typeof(Parallax.ScatterData).GetField("realCount", BindingFlags.Instance | BindingFlags.NonPublic).GetValue(x); }
    unsafe string Regrow(Dictionary<string, string> a)
    {
        var pqs = FlightGlobals.ActiveVessel.mainBody.pqsController;
        if (patient == null)
        {
            var all = new List<PQ>(); foreach (PQ q in pqs.quads) Collect(q, all); Vector3 eye = FlightCamera.fetch.mainCamera.transform.position; patient = new List<Parallax.ScatterSystemQuadData>(); since = 0; before = "";
            foreach (var q in all)
            {
                if (!q.isVisible || !q.meshRenderer.isVisible || (q.transform.position - eye).magnitude > Num(a, "range", 2200)) continue; float* p = MiniSystem.KerbinPlants.Of(q); if (p == null) continue; int oak = 0, pine = 0;
                for (int i = 0; i < 225; i++) { if (p[i * MiniSystem.KerbinPlants.Values] > .5f) oak++; if (p[i * MiniSystem.KerbinPlants.Values + 1] > .5f) pine++; } if (oak + pine < 30) continue;
                Parallax.ScatterSystemQuadData d; if (!Parallax.ScatterComponent.scatterQuadData.TryGetValue(q, out d) || d.quadScatters.Any(x => !x.cleaned && Tree(x))) continue; patient.Add(d);
                var uv = Parallax.PQSMod_Parallax.quadPlanetUVs[q]; if (patient.Count <= 6) before += string.Format(C, "\n{0:F0}m oak{1} pine{2} allowed{3} vert{4:F0}..{5:F0} colour{6} normal{7:F2}: ", (q.transform.position - eye).magnitude, oak, pine, uv.Count(x => x.z > .5f), q.meshVertMin, q.meshVertMax, q.mesh.colors.Length, d.normals.Average(n => n.magnitude)) + string.Join(" ", d.quadScatters.Select(x => x.scatter.scatterName.Replace("Kerbin-", "") + (x.paused ? "(paused)" : x.cleaned ? "(cleaned)" : ":" + Real(x))).ToArray());
            }
            var trees = Parallax.ConfigLoader.parallaxScatterBodies[pqs.name].fastScatters.Where(x => x.scatterName == "Kerbin-OakTree" || x.scatterName == "Kerbin-PineTree").ToArray(); foreach (var d in patient) d.ReinitializeScatters(trees); return null;
        }
        if (since++ < 20) return null; var done = patient; patient = null;
        return "holes=" + done.Count + " closed=" + done.Count(d => d.quadScatters.Any(x => Tree(x) && !x.cleaned && Real(x) > 0)) + " trees=" + done.Sum(d => d.quadScatters.Where(Tree).Sum(x => Real(x))) + before;
    }
    static string Far(Dictionary<string, string> a)
    {
        MiniSystem.Canopy.Show = Num(a, "canopy", 1) > 0; float range = Num(a, "range", 3300);
        foreach (var t in Parallax.ConfigLoader.parallaxScatterBodies["Kerbin"].fastScatters.Where(x => x.scatterName == "Kerbin-OakTree" || x.scatterName == "Kerbin-PineTree"))
        {   // the steps are shares of the range
            float k = t.distributionParams.range / range; t.distributionParams.lod1.range *= k; t.distributionParams.lod2.range *= k; t.distributionParams.range = range; foreach (var q in Parallax.ScatterComponent.scatterQuadData.Values) typeof(Parallax.ScatterSystemQuadData).GetMethod("RecalculateMaxRanges", BindingFlags.Instance | BindingFlags.NonPublic).Invoke(q, null);
        }
        return "canopy=" + MiniSystem.Canopy.Show + " range=" + range.ToString(C);
    }
    unsafe string Stand(Dictionary<string, string> a)
    {
        var pqs = FlightGlobals.ActiveVessel.mainBody.pqsController; var trees = Parallax.ConfigLoader.parallaxScatterBodies[pqs.name].fastScatters.Where(x => x.scatterName == "Kerbin-OakTree" || x.scatterName == "Kerbin-PineTree").ToArray();
        if (patient == null)
        {
            var all = new List<PQ>(); foreach (PQ q in pqs.quads) Collect(q, all); Vector3 eye = FlightCamera.fetch.mainCamera.transform.position; patient = new List<Parallax.ScatterSystemQuadData>(); since = 0;
            foreach (var t in trees) { if (Text(a, "cutoff") != "") t.distributionParams.noiseCutoff = Num(a, "cutoff", 0); if (Text(a, "steep") != "") t.distributionParams.steepPower = Num(a, "steep", 0); }
            foreach (var q in all) { Parallax.ScatterSystemQuadData d; if (q.isVisible && (q.transform.position - eye).magnitude < Num(a, "range", 2200) && MiniSystem.KerbinPlants.Of(q) != null && Parallax.ScatterComponent.scatterQuadData.TryGetValue(q, out d)) { d.ReinitializeScatters(trees); patient.Add(d); } }
            return null;
        }
        if (since++ < 20) return null; var done = patient; patient = null; double want = 0; int real = 0, wooded = 0, empty = 0; string rows = ""; var sizes = new[] { new List<float>(), new List<float>() };
        foreach (var d in done)
        {
            float* p = MiniSystem.KerbinPlants.Of(d.quad); if (p == null) continue; int w = 0; for (int i = 0; i < 225; i++) { if (p[i * 12] > .5f) w++; if (p[i * 12 + 1] > .5f) w++; }
            double area = 0; for (int i = 0; i < d.triangles.Length; i += 3) area += Vector3.Cross(d.vertices[d.triangles[i + 1]] - d.vertices[d.triangles[i]], d.vertices[d.triangles[i + 2]] - d.vertices[d.triangles[i]]).magnitude / 2e6; double wish = w / 225.0 * area * Num(a, "density", 1300);
            foreach (var x in d.quadScatters.Where(Tree)) if (!x.cleaned && Real(x) > 0) { var at = new Parallax.PositionData[Real(x)]; x.outputScatterDataBuffer.GetData(at); sizes[x.scatter.scatterName == "Kerbin-OakTree" ? 0 : 1].AddRange(at.Select(y => y.localScale.y)); } int n = d.quadScatters.Where(Tree).Sum(x => Real(x)); want += wish; real += n; if (w >= 30) { wooded++; if (n == 0) empty++; if (rows.Length < 400) rows += string.Format(C, " {0:F0}/{1}", wish, n); }
        }
        foreach (var z in sizes) { z.Sort(); if (z.Count > 0) rows += string.Format(C, " | height scale n={0} 5%={1:F2} median={2:F2} 95%={3:F2}", z.Count, z[z.Count / 20], z[z.Count / 2], z[z.Count * 19 / 20]); }
        var o = trees[0].distributionParams; return string.Format(C, "cutoff={0} steep={1} noiseInverted={2} | quads={3} wooded={4} empty={5} wanted={6:F0} standing={7} | wanted/standing per quad:{8}", o.noiseCutoff, o.steepPower, trees[0].noiseParams.inverted, done.Count, wooded, empty, want, real, rows);
    }
    unsafe string Differ(Dictionary<string, string> a)
    {
        var body = FlightGlobals.ActiveVessel.mainBody; var pqs = body.pqsController; var all = new List<PQ>(); foreach (PQ q in pqs.quads) Collect(q, all); Vector3 eye = FlightCamera.fetch.mainCamera.transform.position; float range = Num(a, "range", 3000), dens = Num(a, "density", 1300);
        var by = new SortedDictionary<string, double[]>(); Action<string, double, double> add = (k, w, n) => { double[] v; if (!by.TryGetValue(k, out v)) by[k] = v = new double[3]; v[0] += w; v[1] += n; v[2]++; }; var worst = new List<KeyValuePair<double, string>>(); int blocked = 0, tiles = 0, none = 0;
        foreach (var q in all)
        {
            float away = (q.transform.position - eye).magnitude; if (!q.isVisible || away > range) continue; float* p = MiniSystem.KerbinPlants.Of(q); if (p == null) continue; bool wood = false; for (int i = 0; i < 225; i++) wood |= Math.Max(p[i * 12], p[i * 12 + 1]) > .5f; if (!wood) continue; tiles++;
            Parallax.ScatterSystemQuadData d; if (!Parallax.ScatterComponent.scatterQuadData.TryGetValue(q, out d)) { none++; add("tile L" + q.subdivision + " unknown to Parallax", 1, 0); continue; }
            var uv = Parallax.PQSMod_Parallax.quadPlanetUVs[q]; int[] tri = d.triangles; var n = new int[tri.Length / 3]; string kinds = "";
            foreach (var x in d.quadScatters.Where(Tree)) { if (x.cleaned || Real(x) <= 0) { kinds += x.scatter.scatterName + (x.cleaned ? "(cleaned)" : "(0)"); continue; } var at = new Parallax.PositionData[Math.Min(Real(x), x.outputScatterDataBuffer.count)]; x.outputScatterDataBuffer.GetData(at); foreach (var y in at) if (y.index / 3 < n.Length) n[y.index / 3]++; }
            double W = 0, N = 0;
            for (int t = 0; t < n.Length; t++)
            {
                int i = tri[3 * t], j = tri[3 * t + 1], k = tri[3 * t + 2]; float oak = (p[i * 12] + p[j * 12] + p[k * 12]) / 3, pine = (p[i * 12 + 1] + p[j * 12 + 1] + p[k * 12 + 1]) / 3, can = (Math.Max(p[i * 12], p[i * 12 + 1]) + Math.Max(p[j * 12], p[j * 12 + 1]) + Math.Max(p[k * 12], p[k * 12 + 1])) / 3;
                Vector3 up = d.directionsFromCenter[i], c = Vector3.Cross(d.vertices[j] - d.vertices[i], d.vertices[k] - d.vertices[i]); double flat = Math.Abs(Vector3.Dot(c, up)) / 2e6, slope = Math.Sqrt(Math.Max(0, c.sqrMagnitude / Math.Pow(Vector3.Dot(c, up), 2) - 1)), want = can > .5f ? flat * dens : 0, h = (pqs.transform.InverseTransformPoint(q.transform.TransformPoint(d.vertices[i])).magnitude - pqs.radius);
                bool all3 = Math.Min(Math.Max(p[i * 12], p[i * 12 + 1]), Math.Min(Math.Max(p[j * 12], p[j * 12 + 1]), Math.Max(p[k * 12], p[k * 12 + 1]))) > .5f; if (all3 && (uv[i].z <= .5f || uv[j].z <= .5f || uv[k].z <= .5f)) blocked++;
                W += want; N += n[t]; if (want == 0 && n[t] == 0) continue; string L = "L" + q.subdivision + " ";
                add(L + "all", want, n[t]); add(L + "slope " + (Math.Min(1, Math.Floor(slope * 10) / 10)).ToString("F1", C), want, n[t]); add(L + "height " + (h < 5 ? "0-5" : h < 10 ? "5-10" : h < 100 ? "10-100" : h < 1000 ? "100-1000" : "1000+"), want, n[t]); add(L + (all3 ? "inside" : can > .5f ? "edge" : "outside") + (can > .5f && Math.Max(oak, pine) <= .5f ? ", between oak and pine" : ""), want, n[t]);
            }
            if (Math.Abs(W - N) > 25) { Vector3d r = pqs.transform.InverseTransformPoint(q.transform.position); worst.Add(new KeyValuePair<double, string>(Math.Abs(W * .9 - N), string.Format(C, "L{7} lat {0:F3} lon {1:F3}, {2:F0} m high, {3:F0} m off: wanted {4:F0}, standing {5:F0} {6}", Math.Asin(r.normalized.y) * 180 / Math.PI, Math.Atan2(r.z, r.x) * 180 / Math.PI, r.magnitude - pqs.radius, away, W, N, kinds, q.subdivision))); }
        }
        return string.Format(C, "tiles={0} unknown={1} blockedCorners={2}\n", tiles, none, blocked) + string.Join("\n", by.Select(x => string.Format(C, "{0}: wanted {1:F0} standing {2:F0} share {3:F2}", x.Key, x.Value[0], x.Value[1], x.Value[1] / Math.Max(1, x.Value[0]))).ToArray()) + "\n" + string.Join("\n", worst.OrderByDescending(x => x.Key).Take(8).Select(x => x.Value).ToArray());
    }
    static readonly Dictionary<Mesh, Vector3[]> upright = new Dictionary<Mesh, Vector3[]>();
    static string Tilt(Dictionary<string, string> a)
    {
        float c = Num(a, "ny", 1); string said = "";
        foreach (var s in Parallax.ConfigLoader.parallaxScatterBodies["Kerbin"].scatters.Values.Where(x => x.scatterName.Contains("Tree"))) foreach (string f in new[] { "meshLOD1", "meshLOD2" })
        {
            var m = (Mesh)typeof(Parallax.ScatterRenderer).GetField(f).GetValue(s.renderer); if (m == null) continue; if (!upright.ContainsKey(m)) upright[m] = m.normals; int k = 0;
            m.normals = upright[m].Select(n => { n = n.normalized; if (n.y <= c) return n; k++; var side = new Vector2(n.x, n.z); side = (side.magnitude > .15f ? side.normalized : new Vector2(0, 1)) * Mathf.Sqrt(1 - c * c); return new Vector3(side.x, c, side.y); }).ToArray(); said += s.scatterName + f.Substring(4) + ":" + k + "/" + m.vertexCount + " ";
        }
        return said;
    }
    static string Map(Dictionary<string, string> a)
    {
        var c = PlanetariumCamera.fetch; var b = a.ContainsKey("body") ? FlightGlobals.GetBodyByName(a["body"]) : FlightGlobals.GetHomeBody(); c.SetTarget(b); var sun = (Planetarium.fetch.Sun.position - b.position);
        // heading of the camera from the Sun: 0 = full day side, 180 = full night side
        c.camPitch = (float)(Num(a, "pitch", 0) * Math.PI / 180); c.SetDistance((float)Num(a, "distance", 1200)); Vector3 to = ((Vector3)sun).normalized; float best = 9; double want = Math.Cos(Num(a, "from", 120) * Math.PI / 180);
        for (int i = 0; i < 360; i++) { Vector3 d = Quaternion.AngleAxis(i + (float)Planetarium.InverseRotAngle, Vector3.up) * Vector3.back; float e = Mathf.Abs(Vector3.Dot(d, to) - (float)want); if (e < best) { best = e; c.camHdg = i * Mathf.Deg2Rad; } }
        if (a.ContainsKey("ambient")) { float g = (float)Num(a, "ambient", 0); RenderSettings.ambientLight = new Color(g, g, g); }
        return "hdg=" + c.camHdg.ToString(C) + " off=" + best.ToString(C) + " ambient=" + RenderSettings.ambientLight + " " + RenderSettings.ambientMode + " " + RenderSettings.ambientIntensity.ToString(C) + " " + RenderSettings.defaultReflectionMode + " " + RenderSettings.reflectionIntensity.ToString(C) + " lights: " + string.Join(", ", UnityEngine.Object.FindObjectsOfType<Light>().Where(l => l.enabled).Select(l => l.name + " " + l.type + " " + l.intensity.ToString(C) + " mask " + l.cullingMask.ToString("X") + " " + l.color));
    }
    /// KerbinProbe.title: back to the title screen, as the game's own button does it
    static string Title(Dictionary<string, string> a) { HighLogic.LoadScene(GameScenes.MAINMENU); return "going"; }
    static string Scaled(Dictionary<string, string> a)
    {
        var menu = UnityEngine.Object.FindObjectOfType<MainMenu>(); var m = menu ? menu.envLogic.areas.SelectMany(x => x.GetComponentsInChildren<Renderer>(true)).First(x => x.name == "Kerbin" && x.sharedMaterial && x.sharedMaterial.shader.name.Contains("Parallax")).sharedMaterial : (FlightGlobals.currentMainBody ?? FlightGlobals.GetHomeBody()).scaledBody.GetComponent<Renderer>().material; if (a.ContainsKey("set")) m.SetFloat(a["set"], Num(a, "value", 0)); if (a.ContainsKey("map")) { var raw = System.IO.File.ReadAllBytes(a["map"]); int hh = BitConverter.ToInt32(raw, 12), ww = BitConverter.ToInt32(raw, 16), mips = Math.Max(1, BitConverter.ToInt32(raw, 28)); var was = (Texture2D)m.GetTexture("_ColorMap"); var body2 = new byte[raw.Length - 128]; Buffer.BlockCopy(raw, 128, body2, 0, body2.Length); var t = new Texture2D(ww, hh, was.format, mips > 1) { name = a["map"], wrapMode = was.wrapMode, filterMode = was.filterMode, anisoLevel = was.anisoLevel }; t.LoadRawTextureData(body2); t.Apply(false, true); m.SetTexture("_ColorMap", t); }
        if (a.ContainsKey("scan")) { var b = FlightGlobals.GetHomeBody(); if (Num(a, "scan", 0) > 0) { var t = new Texture2D(2, 2); for (int i = 0; i < 4; i++) t.SetPixel(i % 2, i / 2, i % 2 == 0 ? Color.clear : new Color(1, 0, 1, .8f)); t.Apply(); b.SetResourceMap(t); } else b.HideSurfaceResource(); } if (a.ContainsKey("off")) m.DisableKeyword(a["off"]); if (a.ContainsKey("on")) m.EnableKeyword(a["on"]);
        string said = m.shader.name + " [" + string.Join(" ", m.shaderKeywords) + "]"; for (int i = 0; i < m.shader.GetPropertyCount(); i++) { string n = m.shader.GetPropertyName(i); var t = m.shader.GetPropertyType(i); said += " ; " + n + "=" + (t == UnityEngine.Rendering.ShaderPropertyType.Texture ? (m.GetTexture(n) ? m.GetTexture(n).name : "none") : t == UnityEngine.Rendering.ShaderPropertyType.Color || t == UnityEngine.Rendering.ShaderPropertyType.Vector ? m.GetVector(n).ToString() : m.GetFloat(n).ToString(C)); }
        return said;
    }
    static string Layers(Dictionary<string, string> a)
    {
        var body = FlightGlobals.currentMainBody ?? FlightGlobals.GetHomeBody(); string hide = a.ContainsKey("hide") ? a["hide"] : "", show = a.ContainsKey("show") ? a["show"] : ""; int n = 0; var said = new List<string>();
        foreach (var r in Resources.FindObjectsOfTypeAll<Renderer>()) { string of = r.name + "|" + (r.sharedMaterial ? r.sharedMaterial.shader.name : ""); if (hide != "" && of.Contains(hide)) { r.forceRenderingOff = true; n++; } if (show != "" && of.Contains(show)) { r.forceRenderingOff = false; n++; } }
        foreach (var x in body.GetComponentsInChildren<PQS>(true)) said.Add(x.name + " active " + x.isActive + " alt " + x.visibleAltitude.ToString("0", C) + " opacity " + (x.surfaceMaterial && x.surfaceMaterial.HasProperty("_PlanetOpacity") ? x.surfaceMaterial.GetFloat("_PlanetOpacity").ToString(C) : "-") + " shader " + (x.surfaceMaterial ? x.surfaceMaterial.shader.name : "-"));
        foreach (var g in Resources.FindObjectsOfTypeAll<Renderer>().Where(r => r.enabled && r.isVisible && !r.forceRenderingOff).GroupBy(r => (r.sharedMaterial ? r.sharedMaterial.shader.name : "none") + " layer " + r.gameObject.layer).OrderByDescending(g => g.Count()).Take(40)) said.Add(g.Count() + " x " + g.Key + " e.g. " + g.First().name);
        return n + " switched; " + string.Join(" ; ", said);
    }
    static string Shade(Dictionary<string, string> a)
    {
        var b = AssetBundle.LoadFromMemory(System.IO.File.ReadAllBytes("Z:" + Text(a, "file"))); if (b == null) return "no bundle (one of that name is still loaded?)"; string said = "";
        foreach (var x in b.LoadAllAssets<Shader>()) { said += x.name + " " + x.isSupported + " "; if (x.name.EndsWith("Ice")) MiniSystem.IceSheets.Material.shader = x; else foreach (string f in new[] { "material", "whole" }) ((Material)typeof(MiniSystem.Canopy).GetField(f, BindingFlags.Static | BindingFlags.NonPublic).GetValue(null)).shader = x; }
        b.Unload(false); return said;
    }
    static string Wet(Dictionary<string, string> a)
    {
        const BindingFlags any = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic; var type = AppDomain.CurrentDomain.GetAssemblies().Select(x => x.GetType("Atmosphere.WetSurfacesManager")).First(x => x != null);
        object r = type.GetProperty("RenderingManager", any).GetValue(null, null), h = r == null ? null : r.GetType().GetField("trackingRT", any).GetValue(r); if (h == null) return "no wet surfaces"; if (Text(a, "set") != "") { var m = (Material)r.GetType().GetField("wetEffectMaterial", any).GetValue(r); float was = m.GetFloat(Text(a, "set")); m.SetFloat(Text(a, "set"), Num(a, "value", 0)); return Text(a, "set") + " was " + was.ToString(C); } float w = Num(a, "level", 1); var old = RenderTexture.active; string said = "";
        var item = h.GetType().GetProperties(any).First(x => x.GetIndexParameters().Length == 3); foreach (bool flip in new[] { true, false }) { var t = (RenderTexture)item.GetValue(h, new object[] { flip, false, 0 }); RenderTexture.active = t; GL.Clear(false, true, new Color(w, w, w, w)); said += t.width + "x" + t.height + " " + t.format + " "; }
        RenderTexture.active = old; return said + "active=" + (r.GetType().GetField("activeConfig", any).GetValue(r) != null);
    }
    // so many finished pictures in a row, a 60th of a second apart in game time however long each takes: raw RGB24, bottom row first, one after the other in one file
    string filmed; bool filming;
    string Film(Dictionary<string, string> a) { if (filming) { if (filmed == null) return null; filming = false; return filmed; } filming = true; filmed = null; Move(a); StartCoroutine(Filming(Text(a, "file"), (int)Num(a, "frames", 48))); return null; }
    System.Collections.IEnumerator Filming(string file, int frames)
    {
        Time.captureFramerate = 60; for (int i = 0; i < 30; i++) yield return null; var p = new Texture2D(Screen.width, Screen.height, TextureFormat.RGB24, false); string bad = null;
        using (var f = System.IO.File.Create("Z:" + file)) for (int i = 0; i < frames && bad == null; i++) { yield return new WaitForEndOfFrame(); p.ReadPixels(new Rect(0, 0, p.width, p.height), 0, 0, false); byte[] raw = p.GetRawTextureData(); try { f.Write(raw, 0, raw.Length); } catch (Exception e) { bad = e.Message; } }
        Time.captureFramerate = 0; filmed = bad ?? p.width + " " + p.height + " " + frames; Destroy(p);
    }
    // frame by frame: wooded quads between near and far that show neither trees nor an enabled canopy, and how long each stays so
    float gapEnd; int gapFrames, gapQuads, gapBare, gapSplit; readonly Dictionary<PQ, int> gap = new Dictionary<PQ, int>(); readonly SortedDictionary<string, int> gapKinds = new SortedDictionary<string, int>(); readonly HashSet<PQ> known = new HashSet<PQ>();
    unsafe string Gaps(Dictionary<string, string> a)
    {
        var pqs = FlightGlobals.ActiveVessel.mainBody.pqsController; if (gapEnd == 0) { gapEnd = Time.time + Num(a, "secs", 10); gapFrames = gapQuads = gapBare = gapSplit = 0; gap.Clear(); gapKinds.Clear(); known.Clear(); }
        var all = new List<PQ>(); foreach (PQ q in pqs.quads) Collect(q, all); Vector3 eye = FlightCamera.fetch.mainCamera.transform.position; var shown = new HashSet<Transform>(FindObjectsOfType<MeshRenderer>().Where(r => r.name == "canopy" && r.enabled).Select(r => r.transform.parent)); gapFrames++;
        foreach (var q in all)
        {
            float far = (q.transform.position - eye).magnitude; if (far < Num(a, "near", 2750) || far > Num(a, "far", 12000) || !q.isVisible || !q.meshRenderer.isVisible) continue; float* p = MiniSystem.KerbinPlants.Of(q); if (p == null) continue; int wood = 0; for (int i = 0; i < 225; i++) if (p[i * 12 + 10] > .5f) wood++; if (wood < 60) continue;
            gapQuads++; if (gapFrames > 1 && known.Add(q)) gapSplit++; else known.Add(q); if (shown.Contains(q.transform)) { gap.Remove(q); continue; } int n; gap.TryGetValue(q, out n); gap[q] = n + 1; gapBare++; string k = "L" + q.subdivision + "," + (int)(far / 1000) + "km"; gapKinds.TryGetValue(k, out n); gapKinds[k] = n + 1;
        }
        if (Time.time < gapEnd) return null; gapEnd = 0; return string.Format(C, "frames={0} woodQuads={1} newQuads={2} withoutCanopy={3}: {4}", gapFrames, gapQuads, gapSplit, gapBare, string.Join(" ", gapKinds.Select(x => x.Key + "=" + x.Value).ToArray()));
    }
    // frame by frame: every change of a canopy sheet nearer than far: made, gone, switched on or off, given or relieved of the material that does not fade near the camera (close), with its level and distance (hundreds of m to the tile's middle)
    float turnEnd; int turnFrames; Dictionary<PQ, int> was; readonly SortedDictionary<string, int> turns = new SortedDictionary<string, int>(); readonly Dictionary<PQ, int> flips = new Dictionary<PQ, int>();
    string Turns(Dictionary<string, string> a)
    {
        const BindingFlags any = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic; float far = Num(a, "far", 5000); Vector3 eye = FlightCamera.fetch.mainCamera.transform.position; var now = new Dictionary<PQ, int>();
        if (turnEnd == 0) { turnEnd = Time.time + Num(a, "secs", 10); turnFrames = 0; was = null; turns.Clear(); flips.Clear(); }
        var sheets = (System.Collections.IDictionary)typeof(MiniSystem.Canopy).GetField("sheets", any).GetValue(null); FieldInfo on = null, close = null, thing = null; Action<string, PQ> say = (k, q) => { float d = (q.transform.position - eye).magnitude; if (d > far) return; k += " L" + q.subdivision + " " + (int)(d / 250) * 250; int n; turns.TryGetValue(k, out n); turns[k] = n + 1; };
        foreach (System.Collections.DictionaryEntry e in sheets) { var q = (PQ)e.Key; if (q == null) continue; if (on == null) { var t = e.Value.GetType(); on = t.GetField("on", any); close = t.GetField("close", any); thing = t.GetField("thing", any); } now[q] = (thing.GetValue(e.Value) as GameObject != null ? 1 : 0) + ((bool)on.GetValue(e.Value) ? 2 : 0) + ((bool)close.GetValue(e.Value) ? 4 : 0); }
        if (was != null) foreach (var x in now) { int b; if (!was.TryGetValue(x.Key, out b)) { say("new" + ((x.Value & 4) > 0 ? "+close" : ""), x.Key); continue; } int c = b ^ x.Value; if ((c & 4) > 0) { say((x.Value & 4) > 0 ? "close" : "fades", x.Key); int n; flips.TryGetValue(x.Key, out n); flips[x.Key] = n + 1; } if ((c & 2) > 0) say((x.Value & 2) > 0 ? "on" : "off", x.Key); }
        was = now; turnFrames++; if (Time.time < turnEnd) return null; turnEnd = 0; return "frames=" + turnFrames + " tilesThatFlippedTwiceOrMore=" + flips.Values.Count(x => x > 1) + " most=" + (flips.Count > 0 ? flips.Values.Max() : 0) + "\n" + string.Join("\n", turns.Select(x => x.Key + "m: " + x.Value).ToArray());
    }
    // where the space center really stands: buildings, the point the game takes for it, the places craft start from; latitude, longitude, m over the sea, m over the ground of the mesh
    static string Site(Dictionary<string, string> a)
    {
        var b = FlightGlobals.Bodies.Find(x => x.bodyName == "Kerbin"); var o = new List<string>(); Action<string, Transform> say = (n, t) => { double lat, lon, alt; b.GetLatLonAlt(t.position, out lat, out lon, out alt); o.Add(string.Format(C, "{0}: {1:F5} {2:F5} {3:F1} m, over the ground {4:F1}", n, lat, lon, alt, alt - (b.pqsController.GetSurfaceHeight(b.GetRelSurfaceNVector(lat, lon)) - b.Radius))); };
        say("buildings", b.pqsController.GetComponentsInChildren<PQSCity>(true).First(x => x.name == "KSC").transform); if (SpaceCenter.Instance != null) say("SpaceCenter", SpaceCenter.Instance.transform);
        foreach (var f in PSystemSetup.Instance.SpaceCenterFacilities) if (f.spawnPoints != null) foreach (var p in f.spawnPoints) { var t = p.GetSpawnPointTransform(); if (t != null) say(f.name + "/" + p.name, t); }
        return string.Join("\n", o.ToArray());
    }
    static string Rays(Dictionary<string, string> a)
    {
        const BindingFlags all = BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public; Func<string, Type> type = n => AppDomain.CurrentDomain.GetAssemblies().Select(x => x.GetType("Atmosphere." + n)).First(x => x != null);
        var f = type("RaymarchedCloudsQualityManager").GetField("temporalUpscaling", all); if (a.ContainsKey("up")) { f.SetValue(null, Enum.Parse(f.FieldType, a["up"])); type("DeferredRaymarchedVolumetricCloudsRenderer").GetMethod("ReinitAll", all).Invoke(null, null); } return "up=" + f.GetValue(null);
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
        foreach (var s in body.scatters.Values.Where(x => x.scatterName.Contains("Tree") || x.scatterName.Contains("Grass") || x.scatterName.ToLower().Contains("berg"))) for (int i = 0; i < 3; i++)
        {
            var m = (Material)typeof(Parallax.ScatterRenderer).GetField("instancedMaterialLOD" + i, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic).GetValue(s.renderer); if (m == null) continue;
            var g = new uint[5]; ((ComputeBuffer)typeof(Parallax.ScatterRenderer).GetField("indirectArgsLOD" + i, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic).GetValue(s.renderer)).GetData(g); o.Add(s.scatterName + i + "drawn=" + g[1]); o.Add(Of(s.scatterName + i, m, new[] { "_MainTex" }));
        }
        var sheets = FindObjectsOfType<MeshRenderer>().Where(x => x.name == "canopy").ToList(); o.Add("sheets=" + sheets.Count(x => x.enabled) + " mode=" + (sheets.Count > 0 ? sheets[0].motionVectorGenerationMode.ToString() : "-"));
        if (sheets.Count > 0) o.Add(Of("canopy", sheets[0].sharedMaterial, new[] { "_Broad", "_Needle", "_BroadN", "_NeedleN" })); return string.Join("\n", o.ToArray());
    }
}

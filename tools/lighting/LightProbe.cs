// Test only: changes the game's lighting while it runs (lightLab.py). Commands of FarmAgent.
// Build: M=~/kspfarm/stockref/KSP_x64_Data/Managed; csc -nologo -target:library -langversion:8 -out:$HOME/minisystem/logs/lighting/bin/LightProbe.dll -r:$M/Assembly-CSharp.dll -r:$M/UnityEngine.dll -r:$M/UnityEngine.CoreModule.dll -r:$M/UnityEngine.ImageConversionModule.dll LightProbe.cs
//   LightProbe.profile file=/abs/x.cfg [fixed=1]   applies a TUFX profile from a file (or name=Vision, an installed one); fixed=1: exposure without adapting over time, so a paused game shows the final picture
//   LightProbe.grab file= [image=DLSS result]       saves an internal image as PNG (screenshots are black on DirectX 12)
//   LightProbe.iva [on=1]                         cockpit view, or back out
//   LightProbe.ambient brightness= tint=           Deferred's ambient light
//   LightProbe.shadows on=1 distance=50000 resolution=8192 splits=.0015,.015,.15 bias= normal=     Scatterer's long-distance terrain shadows, as its own settings would at a scene's start
//   LightProbe.hold lat= lon= height=              craft upright, that high above the ground, until height=0
//   LightProbe.sun elevation=10 morning=1          moves time forward to when the Sun stands that high over the craft; without elevation: where it stands
//   LightProbe.cam pitch= heading= distance= fov=  degrees, metres; heading as a compass
//   LightProbe.watch [on=1]                        copies the picture before any image effect and the surfaces' own colour, for:
//   LightProbe.measure                             light in numbers (KSP's own, gamma): sky and ground of the picture, ground's own colour, the reflection probe by side (Deferred's ambient light), the Sun
//   LightProbe.wet [on=0|1] [file=/abs/x.png]    EVE's wet ground: its drawing off or on (disabling its component does nothing), and how wet: rain mask of each layer and the wetness map at the craft (texel by longitude + 180, latitude + 90; also mirrored)
//   LightProbe.state                               craft, place, Sun, cameras' HDR, shadows, profile
using System; using System.Collections.Generic; using System.Globalization; using System.Linq; using System.Reflection; using UnityEngine;

[KSPAddon(KSPAddon.Startup.Instantly, true)]
public class LightProbe : MonoBehaviour
{
    const BindingFlags BF = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance | BindingFlags.FlattenHierarchy;
    static readonly CultureInfo C = CultureInfo.InvariantCulture;
    static string T(Dictionary<string, string> a, string k, string d = "") { string v; return a.TryGetValue(k, out v) ? v : d; }
    static float N(Dictionary<string, string> a, string k, float d) { string v; return a.TryGetValue(k, out v) && v != "" ? float.Parse(v, C) : d; }
    static Type Find(string n) { foreach (var x in AppDomain.CurrentDomain.GetAssemblies()) { Type t = null; try { t = x.GetType(n); } catch { } if (t != null) return t; } throw new Exception("no type " + n); }
    static object Get(object o, Type t, string n) { for (; t != null; t = t.BaseType) { var f = t.GetField(n, BF); if (f != null) return f.GetValue(o); var p = t.GetProperty(n, BF); if (p != null) return p.GetValue(o, null); } throw new Exception("no " + n); }
    static object Loader { get { return Get(null, Find("TUFX.TexturesUnlimitedFXLoader"), "INSTANCE"); } }
    double lat, lon, height;

    void Awake()
    {
        DontDestroyOnLoad(gameObject); const string key = "FarmAgent.commands";
        var all = AppDomain.CurrentDomain.GetData(key) as Dictionary<string, Func<Dictionary<string, string>, string>>;
        if (all == null) AppDomain.CurrentDomain.SetData(key, all = new Dictionary<string, Func<Dictionary<string, string>, string>>());
        all["LightProbe.profile"] = Profile; all["LightProbe.shadows"] = Shadows; all["LightProbe.sun"] = Sun; all["LightProbe.state"] = a => State();
        all["LightProbe.ambient"] = a => { Shader.SetGlobalFloat("deferredAmbientBrightness", N(a, "brightness", .9f)); Shader.SetGlobalFloat("deferredAmbientTint", N(a, "tint", .7f)); return "ambient " + Shader.GetGlobalFloat("deferredAmbientBrightness") + " " + Shader.GetGlobalFloat("deferredAmbientTint"); };
        all["LightProbe.grab"] = a => { var n = T(a, "image", "DLSS result"); var r = Resources.FindObjectsOfTypeAll<RenderTexture>().Where(x => x.name == n && x.IsCreated()).OrderByDescending(x => x.width).FirstOrDefault(); if (r == null) throw new Exception("no " + n);
            var old = RenderTexture.active; var t = new Texture2D(r.width, r.height, TextureFormat.RGB24, false); RenderTexture.active = r; t.ReadPixels(new Rect(0, 0, r.width, r.height), 0, 0); RenderTexture.active = old; System.IO.File.WriteAllBytes("Z:" + a["file"], t.EncodeToPNG()); Destroy(t); return n + " " + r.width + "x" + r.height; };
        all["LightProbe.iva"] = a => T(a, "on", "1") == "1" ? "iva " + CameraManager.Instance.SetCameraIVA() : Out();
        all["LightProbe.watch"] = a => Watch(N(a, "on", 1) == 1); all["LightProbe.measure"] = a => Measure();
        all["LightProbe.wet"] = Wet;
        all["LightProbe.hold"] = a => { height = N(a, "height", 0); if (a.ContainsKey("lat")) { lat = N(a, "lat", 0); lon = N(a, "lon", 0); } return "hold " + height; };
        all["LightProbe.cam"] = a => { var f = FlightCamera.fetch; f.setMode(FlightCamera.Modes.FREE); f.camPitch = N(a, "pitch", 5) * Mathf.Deg2Rad; f.camHdg = N(a, "heading", 0) * Mathf.Deg2Rad; f.SetDistanceImmediate(N(a, "distance", 60)); if (a.ContainsKey("fov")) f.SetFoV(N(a, "fov", 60)); return "cam"; };
    }

    void FixedUpdate()
    {
        if (height <= 0 || !HighLogic.LoadedSceneIsFlight) return; var v = FlightGlobals.ActiveVessel; if (v == null || v.packed) return; var b = v.mainBody;
        double ground = Math.Max(0, b.pqsController.GetSurfaceHeight(b.GetRelSurfaceNVector(lat, lon)) - b.Radius); Vector3d at = b.GetWorldSurfacePosition(lat, lon, ground + height);
        v.SetRotation(Quaternion.FromToRotation(v.ReferenceTransform.up, (at - b.position).normalized) * v.vesselTransform.rotation, false);
        v.SetPosition(at, true); v.SetWorldVelocity((b.inverseRotation ? Vector3d.zero : b.getRFrmVel(at)) - Krakensbane.GetFrameVelocity());
    }

    static string Profile(Dictionary<string, string> a)
    {
        var o = Loader; var t = o.GetType(); object p; var kind = Find("TUFX.TUFXProfile");
        if (a.ContainsKey("file")) { var n = ConfigNode.Load("Z:" + a["file"]).GetNode("TUFX_PROFILE"); p = Activator.CreateInstance(kind, new object[] { new UrlDir.UrlConfig(null, n) }); }
        else { p = ((System.Collections.IDictionary)Get(o, t, "Profiles"))[T(a, "name", "Vision")]; kind.GetMethod("ReloadFromNode").Invoke(p, null); }
        if (N(a, "fixed", 0) > 0) foreach (var s in (System.Collections.IEnumerable)Get(p, kind, "Settings")) if (s.GetType().Name == "AutoExposure") { var e = Get(s, s.GetType(), "eyeAdaptation"); var f = e.GetType().GetField("value", BF); f.SetValue(e, Enum.Parse(f.FieldType, "Fixed")); }
        var scene = Find("TUFX.Utils").GetMethod("GetCurrentScene", BF).Invoke(null, null); t.GetMethod("ApplyProfile", BF).Invoke(o, new[] { p, scene }); return Get(p, kind, "ProfileName") + " in " + scene;
    }

    static string Shadows(Dictionary<string, string> a)
    {
        var t = Find("Scatterer.Scatterer"); var o = Get(null, t, "Instance"); var s = Get(o, t, "mainSettings"); var k = s.GetType(); bool on = N(a, "on", 1) > 0; var sp = T(a, "splits", ".0015,.015,.15").Split(',').Select(x => float.Parse(x, C)).ToArray(); var split = new Vector3(sp[0], sp[1], sp[2]);
        k.GetField("terrainShadows", BF).SetValue(s, on); k.GetField("unifiedCamShadowsDistance", BF).SetValue(s, N(a, "distance", 50000)); k.GetField("unifiedCamShadowResolutionOverride", BF).SetValue(s, (int)N(a, "resolution", 8192)); k.GetField("unifiedCamShadowCascadeSplitsOverride", BF).SetValue(s, split);
        k.GetField("unifiedCamShadowBiasOverride", BF).SetValue(s, N(a, "bias", 0)); k.GetField("unifiedCamShadowNormalBiasOverride", BF).SetValue(s, N(a, "normal", 0));
        var tw = Find("Scatterer.TweakShadowCascades"); var cam = ((Camera)Get(o, t, "nearCamera")).gameObject; var old = cam.GetComponent(tw); if (old != null) DestroyImmediate(old);
        t.GetMethod("SetShadows", BF).Invoke(o, null);
        if (on) tw.GetMethod("Init").Invoke(cam.AddComponent(tw), new object[] { split });
        else foreach (var b in FlightGlobals.Bodies) if (b.pqsController != null) b.pqsController.meshCastShadows = false;
        return "shadows " + on + " " + QualitySettings.shadowDistance + " m, " + QualitySettings.shadowCascades + " cascades";
    }

    static double Elevation(double dt, out bool rising)
    {
        var v = FlightGlobals.ActiveVessel; var b = v.mainBody; Vector3d sun = (FlightGlobals.Bodies[0].position - b.position).normalized, up = (v.GetWorldPos3D() - b.position).normalized, axis = b.angularVelocity.normalized;
        Func<double, double> at = s => { double w = b.angularVelocity.magnitude * s, c = Math.Cos(w), n = Math.Sin(w); Vector3d u = up * c + Vector3d.Cross(axis, up) * n + axis * (Vector3d.Dot(axis, up) * (1 - c)); return 90 - Math.Acos(Math.Max(-1, Math.Min(1, Vector3d.Dot(u, sun)))) * 180 / Math.PI; };
        double e = at(dt); rising = at(dt + 20) > e; return e;
    }

    static string Sun(Dictionary<string, string> a)
    {
        bool r; if (!a.ContainsKey("elevation")) return "sun " + Elevation(0, out r).ToString("F1", C) + (r ? " rising" : " setting");
        double want = N(a, "elevation", 10); bool morning = N(a, "morning", 1) > 0; double best = 1e9, when = 0, day = FlightGlobals.ActiveVessel.mainBody.rotationPeriod;
        for (double s = 0; s < day; s += 20) { double e = Math.Abs(Elevation(s, out r) - want); if (r == morning && e < best) { best = e; when = s; } }
        Planetarium.fetch.time = Planetarium.GetUniversalTime() + when; return "moved " + when.ToString("F0", C) + " s, off by " + best.ToString("F1", C) + " deg";
    }

    static string Out() { CameraManager.Instance.SetCameraFlight(); return "outside"; }
    static RenderTexture seen, own; static UnityEngine.Rendering.CommandBuffer cbSeen, cbOwn; static Camera watched;
    static string Watch(bool on)
    {
        if (watched != null) { watched.RemoveCommandBuffer(UnityEngine.Rendering.CameraEvent.BeforeImageEffects, cbSeen); watched.RemoveCommandBuffer(UnityEngine.Rendering.CameraEvent.AfterGBuffer, cbOwn); watched = null; }
        if (!on) return "off"; watched = Camera.allCameras.First(c => c.name == "Camera 00");
        seen = new RenderTexture(320, 180, 0, RenderTextureFormat.ARGBFloat); own = new RenderTexture(320, 180, 0, RenderTextureFormat.ARGBFloat); seen.Create(); own.Create();
        cbSeen = new UnityEngine.Rendering.CommandBuffer { name = "LightProbe seen" }; cbSeen.Blit(UnityEngine.Rendering.BuiltinRenderTextureType.CameraTarget, seen);
        cbOwn = new UnityEngine.Rendering.CommandBuffer { name = "LightProbe own" }; cbOwn.Blit(UnityEngine.Rendering.BuiltinRenderTextureType.GBuffer0, own);
        watched.AddCommandBuffer(UnityEngine.Rendering.CameraEvent.BeforeImageEffects, cbSeen); watched.AddCommandBuffer(UnityEngine.Rendering.CameraEvent.AfterGBuffer, cbOwn); return "on";
    }
    static UnityEngine.Rendering.CommandBuffer cbWet; static Camera wetCam;
    static string At(Texture t, string n, string file = "")
    {
        var r = t as RenderTexture; if (r == null) return "\n" + n + " none"; var c = Read(r, -1, 0); var v = FlightGlobals.ActiveVessel; int w = r.width, h = r.height, y = Mathf.Clamp((int)((v.latitude + 90) / 180 * h), 0, h - 1); var s = "\n" + n + " " + w + "x" + h + " " + r.format + " most " + c.Max(x => x.r).ToString("F3", C) + "," + c.Max(x => x.g).ToString("F3", C) + "," + c.Max(x => x.b).ToString("F3", C) + "," + c.Max(x => x.a).ToString("F3", C);
        foreach (double u in new[] { v.longitude + 180, 180 - v.longitude, v.longitude + 90, 90 - v.longitude, v.longitude, -v.longitude, v.longitude - 90, 270 - v.longitude }) { int x = (int)((u % 360 + 360) % 360 / 360 * w) % w; var p = c[y * w + x]; s += string.Format(C, " | {0:F0}: {1:F3},{2:F3},{3:F3},{4:F3}", (u % 360 + 360) % 360, p.r, p.g, p.b, p.a); }
        if (file != "") { var o = new Texture2D(w, h, TextureFormat.RGB24, false); o.SetPixels(c); System.IO.File.WriteAllBytes("Z:" + file, o.EncodeToPNG()); UnityEngine.Object.Destroy(o); } return s;
    }
    static string Wet(Dictionary<string, string> a)
    {
        const UnityEngine.Rendering.CameraEvent E = (UnityEngine.Rendering.CameraEvent)21; var s = "";
        if (T(a, "on") == "0" && cbWet == null) foreach (var k in Camera.allCameras) foreach (var b in k.GetCommandBuffers(E)) if (b.name.StartsWith("EVE Wet")) { cbWet = b; wetCam = k; k.RemoveCommandBuffer(E, b); s += "off "; }
        if (T(a, "on") == "1" && cbWet != null) { wetCam.AddCommandBuffer(E, cbWet); cbWet = null; s += "on "; }
        var m = Get(null, Find("Atmosphere.WetSurfacesManager"), "wetSurfacesRenderingManager"); var mat = (Material)Get(m, m.GetType(), "wetEffectMaterial"); s += "craft " + Get(m, m.GetType(), "currentCraftWetLevel"); int i = 0;
        foreach (var e in (System.Collections.IEnumerable)Get(m, m.GetType(), "registeredSurfaces")) { var val = Get(e, e.GetType(), "Value"); foreach (var x in (System.Collections.IEnumerable)Get(val, val.GetType(), "surfaces")) s += At((Texture)Get(x, x.GetType(), "accumulationTexture"), "rain " + i++, T(a, "file") == "" ? "" : T(a, "file").Replace(".png", "_rain" + i + ".png")); }
        var h = Get(m, m.GetType(), "trackingRT"); var get = h.GetType().GetMethod("get_Item", new[] { typeof(bool), typeof(bool), typeof(int) }); s += At((Texture)get.Invoke(h, new object[] { true, false, 0 }), "wetness", T(a, "file")); return s;
    }
    static Color[] Read(RenderTexture r, int face, int mip)
    {
        var old = RenderTexture.active; int w = Math.Max(1, r.width >> mip), h = Math.Max(1, r.height >> mip); if (face < 0) RenderTexture.active = r; else Graphics.SetRenderTarget(r, mip, (CubemapFace)face);
        var t = new Texture2D(w, h, TextureFormat.RGBAFloat, false, true); t.ReadPixels(new Rect(0, 0, w, h), 0, 0); t.Apply(); var c = t.GetPixels(); UnityEngine.Object.Destroy(t); RenderTexture.active = old; return c;
    }
    static string Mean(IEnumerable<Color> c) { var l = c.ToArray(); if (l.Length == 0) return "-"; var m = l.Select(x => .2126f * x.r + .7152f * x.g + .0722f * x.b).OrderBy(x => x).ToArray(); return string.Format(C, "{0:F3},{1:F3},{2:F3} (mid {3:F3}, 95% {4:F3})", l.Average(x => x.r), l.Average(x => x.g), l.Average(x => x.b), m[m.Length / 2], m[m.Length * 95 / 100]); }
    static string Measure()
    {
        var s = new System.Text.StringBuilder(); var a = Read(seen, -1, 0); var b = Read(own, -1, 0); int n = a.Length;
        var ground = Enumerable.Range(0, n).Where(i => b[i].r + b[i].g + b[i].b > .02f && (i % 320 < 130 || i % 320 > 190)).ToArray(); var sky = Enumerable.Range(0, n).Where(i => b[i].r + b[i].g + b[i].b <= .02f && (i % 320 < 130 || i % 320 > 190)).ToArray();
        s.Append("sky " + Mean(sky.Select(i => a[i])) + "\nground " + Mean(ground.Select(i => a[i])) + "\nown colour " + Mean(ground.Select(i => b[i])));
        foreach (var p in Resources.FindObjectsOfTypeAll<ReflectionProbe>().Where(x => x.isActiveAndEnabled)) { var r = p.texture as RenderTexture; if (r == null) { s.Append("\nprobe " + p.name + " no picture"); continue; } s.Append("\nprobe " + p.name + " " + r.width + " " + r.format + " hdr " + p.hdr + " intensity " + p.intensity + " mask " + p.cullingMask + " at " + p.transform.position); foreach (int f in new[] { 0, 1, 2, 3, 4, 5 }) s.Append("\n   " + (CubemapFace)f + " " + Mean(Read(r, f, 0))); }
        var up = FlightGlobals.upAxis; s.Append("\nup " + (Vector3)up + "\nambientLight " + RenderSettings.ambientLight + " mode " + RenderSettings.ambientMode + "\nsun " + global::Sun.Instance.sunLight.intensity + " " + global::Sun.Instance.sunLight.color); return s.ToString();
    }
    static string State()
    {
        var o = new List<string>(); var v = FlightGlobals.ActiveVessel; if (v != null) { bool r; o.Add(string.Format(C, "{0} {1:F4} {2:F4} alt {3:F0} radar {4:F0} {5} sun {6:F1} {7}", v.vesselName, v.latitude, v.longitude, v.altitude, v.radarAltitude, v.mainBody.bodyName, Elevation(0, out r), r ? "rising" : "setting")); }
        o.Add("ut " + Planetarium.GetUniversalTime().ToString("F0", C)); o.Add("profile " + Get(Get(Loader, Loader.GetType(), "currentProfile"), Find("TUFX.TUFXProfile"), "ProfileName"));
        o.Add(string.Join(", ", Camera.allCameras.OrderBy(c => c.depth).Select(c => c.name + (c.allowHDR ? " hdr " : " ldr ") + c.pixelWidth + "x" + c.pixelHeight + " " + c.actualRenderingPath).ToArray())); o.Add("shadows " + QualitySettings.shadowDistance + " x" + QualitySettings.shadowCascades); o.Add("ambient " + Shader.GetGlobalFloat("deferredAmbientBrightness")); return string.Join(" | ", o.ToArray());
    }
}

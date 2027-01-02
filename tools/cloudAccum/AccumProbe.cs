// Test only (session.py builds it into ~/KSP-RT's FarmAgent): the same flight twice over, with EVE's accumulation or ours, and the frames saved.
//   AccumProbe.shot file= up=x12 on=1 ut= lat= lon= height= speed= heading= turn= frames=90 n=1
//   AccumProbe.set blend= gamma= spread=          AccumProbe.reload file=cloudaccum.bundle
using System; using System.Collections; using System.Collections.Generic; using System.Globalization; using System.Linq; using System.Reflection; using UnityEngine;
[KSPAddon(KSPAddon.Startup.Instantly, true)]
public class AccumProbe : MonoBehaviour
{
    const BindingFlags All = BindingFlags.Static | BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
    bool busy, flying, held; string done; double lat, lon, height, speed, heading; Quaternion start; float turn;
    static Type Find(string n) => AppDomain.CurrentDomain.GetAssemblies().Select(x => x.GetType(n)).First(x => x != null);
    static float N(Dictionary<string, string> a, string k, float d) => a.ContainsKey(k) ? float.Parse(a[k], CultureInfo.InvariantCulture) : d;
    void Start()
    {
        DontDestroyOnLoad(gameObject); var all = AppDomain.CurrentDomain.GetData("FarmAgent.commands") as Dictionary<string, Func<Dictionary<string, string>, string>>;
        if (all == null) AppDomain.CurrentDomain.SetData("FarmAgent.commands", all = new Dictionary<string, Func<Dictionary<string, string>, string>>());
        all["AccumProbe.shot"] = Shot;
        all["AccumProbe.fps"] = a => { if (counting) { if (rate == null) return null; counting = false; return rate; } counting = true; rate = null; Find("MiniSystem.CloudAccum").GetField("On").SetValue(null, N(a, "on", 1) > 0); StartCoroutine(Count()); return null; };
        all["AccumProbe.set"] = a => { var t = Find("MiniSystem.CloudAccum"); foreach (var k in a) { var f = t.GetField(char.ToUpper(k.Key[0]) + k.Key.Substring(1)); if (f != null && f.FieldType == typeof(float)) f.SetValue(null, N(a, k.Key, 0)); } return "set"; };
        all["AccumProbe.reload"] = a =>
        {
            var b = AssetBundle.LoadFromFile(a["file"]); var s = b.LoadAllAssets<Shader>()[0]; b.Unload(false); var t = Find("MiniSystem.CloudAccum");
            t.GetField("shader", All).SetValue(null, s); ((IDictionary)t.GetField("ours", All).GetValue(null)).Clear(); return "shader " + s.isSupported;
        };
    }
    bool counting; string rate;
    IEnumerator Count()
    {
        Time.captureFramerate = 0; for (int i = 0; i < 60; i++) yield return null;
        float t = Time.realtimeSinceStartup; int n = 0; while (Time.realtimeSinceStartup - t < 6) { n++; yield return null; }
        rate = (n / (Time.realtimeSinceStartup - t)).ToString("f1", CultureInfo.InvariantCulture) + " vsync=" + QualitySettings.vSyncCount + " cap=" + Application.targetFrameRate;
    }
    string Shot(Dictionary<string, string> a)
    {
        if (busy) { if (done == null) return null; busy = false; return done; }
        busy = true; done = null; Find("MiniSystem.CloudAccum").GetField("On").SetValue(null, N(a, "on", 1) > 0);
        var f = Find("Atmosphere.RaymarchedCloudsQualityManager").GetField("temporalUpscaling", All);
        if (a.ContainsKey("up") && f.GetValue(null).ToString() != a["up"]) { f.SetValue(null, Enum.Parse(f.FieldType, a["up"])); Find("Atmosphere.DeferredRaymarchedVolumetricCloudsRenderer").GetMethod("ReinitAll", All).Invoke(null, null); }
        StartCoroutine(Run(a)); return null;
    }
    IEnumerator Run(Dictionary<string, string> a)
    {
        Time.captureFramerate = 60; flying = false; if (a.ContainsKey("ut")) Planetarium.SetUniversalTime(double.Parse(a["ut"], CultureInfo.InvariantCulture));
        lat = N(a, "lat", 0); lon = N(a, "lon", 0); height = N(a, "height", 4000); speed = N(a, "speed", 0); heading = N(a, "heading", 270) * Math.PI / 180; turn = N(a, "turn", 0);
        var cam = FlightCamera.fetch; Transform pivot = null;
        for (int i = 0; i < 120; i++)
        {
            yield return null;
            if (i == 10) { cam.DeactivateUpdate(); pivot = cam.transform.parent; if (!held) { start = pivot.localRotation; held = true; } pivot.localRotation = start; pivot.rotation = Quaternion.AngleAxis(turn, (Vector3)FlightGlobals.ActiveVessel.upAxis) * pivot.rotation; }
        }
        flying = speed > 0; int frames = (int)N(a, "frames", 90), n = (int)N(a, "n", 1);
        for (int i = 0; i < frames; i++) yield return null;
        for (int i = 0; i < n; i++)
        {
            yield return new WaitForEndOfFrame();
            var p = new Texture2D(Screen.width, Screen.height, TextureFormat.RGB24, false); p.ReadPixels(new Rect(0, 0, p.width, p.height), 0, 0, false); System.IO.File.WriteAllBytes("Z:" + a["file"] + "." + i, p.GetRawTextureData()); Destroy(p);
            yield return null;
        }
        Time.captureFramerate = 0; flying = false; cam.ActivateUpdate(); done = Screen.width + " " + Screen.height + " ut=" + Planetarium.GetUniversalTime().ToString("f0", CultureInfo.InvariantCulture);
    }
    void FixedUpdate()
    {
        if (height <= 0 || !HighLogic.LoadedSceneIsFlight) return; var v = FlightGlobals.ActiveVessel; if (v == null || v.packed) return; var b = v.mainBody;
        Vector3d pos = v.GetWorldPos3D(), up = v.upAxis;
        if (flying)
        {
            Vector3d north = Vector3d.Exclude(up, b.transform.up).normalized, east = Vector3d.Cross(up, north), ahead = north * Math.Cos(heading) + east * Math.Sin(heading);
            v.SetWorldVelocity((b.inverseRotation ? Vector3d.zero : b.getRFrmVel(pos)) + ahead * speed + up * Math.Max(-120, Math.Min(120, height - b.GetAltitude(pos))) - Krakensbane.GetFrameVelocity()); return;
        }
        Vector3d at = b.GetWorldSurfacePosition(lat, lon, height); v.SetPosition(at, true); v.SetWorldVelocity((b.inverseRotation ? Vector3d.zero : b.getRFrmVel(at)) - Krakensbane.GetFrameVelocity());
    }
}

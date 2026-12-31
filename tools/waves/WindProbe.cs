// Test only: a weather for Keystone with one wind and rain everywhere, to see Natural Ocean (IshiakiZ) at any sea. Commands of FarmAgent.
// Build: tools/waves/build.sh (needs Keystone.dll)
//   WindProbe.wind [east=] [north=] [rain=] [sun=] [sky=] [grey=]    m/s, 0..1; the sea takes it at once instead of over ten minutes
//   WindProbe.clear [land=1] [n=6]                                 coasts (land=0: open sea) under a clear sky in our own weather now: lat lon, compass heading out to sea
//   WindProbe.ours                                                   the wind of our own weather (MiniSystem.Weather.WindAt)
using System; using System.Collections.Generic; using System.Globalization; using System.Reflection; using Keystone; using UnityEngine;

[KSPAddon(KSPAddon.Startup.MainMenu, true)]
public class WindProbe : MonoBehaviour, IWeather
{
    const BindingFlags BF = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance;
    static Vector3d wind = new Vector3d(-4.5, -1, 0); static float rain; static WeatherShade shade = WeatherShade.Clear;
    static Type Find(string n) { foreach (var x in AppDomain.CurrentDomain.GetAssemblies()) { Type t = null; try { t = x.GetType(n); } catch { } if (t != null) return t; } throw new Exception("no type " + n); }
    static float N(Dictionary<string, string> a, string k, double d) { string v; return a.TryGetValue(k, out v) ? float.Parse(v, CultureInfo.InvariantCulture) : (float)d; }
    public string Name { get { return "WindProbe"; } }
    public WeatherHere At(CelestialBody b, double la, double lo, double ut) { return new WeatherHere { Wind = wind, Rain = rain, Seeing = 100000, Temperature = 293, Drift = wind }; }
    public Vector3d Wind(CelestialBody b, Vector3d w, double ut) { Vector3d up = (w - b.position).normalized, e = Vector3d.Cross(up, b.transform.up).normalized, n = Vector3d.Cross(e, up); return e * wind.x + n * wind.y; }
    public float Cloud(CelestialBody b, double la, double lo, double al, double ut) { return 0; }
    public int Cells(CelestialBody b, double la, double lo, double r, double ut, List<WeatherCell> into) { return 0; }
    public WeatherShade Shade(CelestialBody b, Vector3d w, Vector3d s, double ut) { return shade; }
    static string Now()
    {
        object sea = Find("NaturalOcean.Sea").GetField("instance", BF).GetValue(null); if (sea == null) return "no sea"; sea.GetType().GetField("seaSet", BF).SetValue(sea, false);
        return "wind " + wind + " rain " + rain + " | " + sea.GetType().GetField("Report", BF).GetValue(null);
    }
    static string Clear(bool land, int n)
    {
        var t = Find("MiniSystem.Weather"); object me = t.GetField("Me", BF).GetValue(null), step = t.GetMethod("Nearest", BF).Invoke(me, null); var air = (byte[])step.GetType().GetField("Air", BF).GetValue(step); var b = FlightGlobals.GetHomeBody();
        int W = 512, H = 256; var found = new List<KeyValuePair<float, string>>(); Func<int, int, int, float> V = (i, j, c) => Mathf.HalfToFloat(BitConverter.ToUInt16(air, ((j * W + (i + W) % W) * 4 + c) * 2));
        for (int j = 70; j < 186; j++) for (int i = 0; i < W; i++)
        {
            float worst = 0; for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) worst = Mathf.Max(worst, Mathf.Max(V(i + x, j + y, 0), 5 * Mathf.Max(V(i + x, j + y, 1), Mathf.Max(Mathf.Abs(V(i + x, j + y, 2)), V(i + x, j + y, 3))))); if (worst > .45f) continue;
            double la = 90 - (j + .5) * 180 / H, lo = (i + .5) * 360 / W - 180; if (b.TerrainAltitude(la, lo, true) > -5) continue; double far = land ? .7 : 3; string at = null; int lands = 0;
            for (int k = 0; k < 16; k++) { double g = k * Math.PI / 8, y = Math.Cos(g), x = Math.Sin(g) / Math.Cos(la * Math.PI / 180); if (b.TerrainAltitude(la + far * y, lo + far * x, true) <= 0) continue; lands++; if (land && at == null) { double p = 0, q = far; for (int r = 0; r < 24; r++) { double m = (p + q) / 2; if (b.TerrainAltitude(la + m * y, lo + m * x, true) > 0) q = m; else p = m; } at = (la + p * y).ToString("F5") + " " + (lo + p * x).ToString("F5") + " " + (k * 22.5 + 180) % 360; } }
            if (land ? at != null : lands == 0) found.Add(new KeyValuePair<float, string>(worst, (at ?? la.ToString("F4") + " " + lo.ToString("F4") + " 80")));
        }
        found.Sort((p, q) => p.Key.CompareTo(q.Key)); string o = found.Count + " places"; for (int k = 0; k < n && k * (found.Count / n + 1) < found.Count; k++) { var f = found[k]; o += "\n" + f.Value + " worst " + f.Key.ToString("F2"); } return o;
    }
    void Start()
    {
        DontDestroyOnLoad(gameObject); if (Keystone.Weather.Provider == null) Keystone.Weather.Provider = this;
        var all = AppDomain.CurrentDomain.GetData("FarmAgent.commands") as Dictionary<string, Func<Dictionary<string, string>, string>>; if (all == null) { Debug.Log("[WindProbe] no FarmAgent"); return; }
        all["WindProbe.wind"] = a => { wind = new Vector3d(N(a, "east", wind.x), N(a, "north", wind.y), 0); rain = N(a, "rain", rain); shade.Sun = N(a, "sun", shade.Sun); shade.Sky = N(a, "sky", shade.Sky); shade.Grey = N(a, "grey", shade.Grey); return Now(); };
        all["WindProbe.ours"] = a => { var v = FlightGlobals.ActiveVessel; var t = Find("MiniSystem.Weather"); var u = (Vector2)t.GetMethod("WindAt", BF).Invoke(t.GetField("Me", BF).GetValue(null), new object[] { v.latitude, ((v.longitude + 180) % 360 + 360) % 360 }); wind = new Vector3d(u.x, u.y, 0); return Now(); };
        all["WindProbe.clear"] = a => Clear(N(a, "land", 1) > 0, (int)N(a, "n", 6));
        all["WindProbe.sea"] = a => { object s = Find("NaturalOcean.Sea").GetField("instance", BF).GetValue(null); return "" + s.GetType().GetField("Report", BF).GetValue(null); };
    }
}

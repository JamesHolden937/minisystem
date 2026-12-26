// Farm only: lists everything the game sets on Kerbin's surface (PQSCity, PQSCity2, decals) and the ground heights round the space center, at the main menu -> Cities.txt, CitiesGround.f32 in the game folder. Built and read by cities.py.
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;

[KSPAddon(KSPAddon.Startup.MainMenu, true)]
public class Cities : MonoBehaviour
{
    static readonly CultureInfo C = CultureInfo.InvariantCulture;
    static string At(CelestialBody b, Vector3d d) { d = d.normalized; return string.Format(C, "{0:F5},{1:F5}", System.Math.Asin(d.y) * 180 / System.Math.PI, System.Math.Atan2(d.z, d.x) * 180 / System.Math.PI); }
    void Start()
    {
        var b = FlightGlobals.Bodies.First(x => x.isHomeWorld); PQS q = b.pqsController; var s = new StringBuilder();
        System.Func<Vector3d, double> ground = d => q.GetSurfaceHeight(d.normalized) - q.radius;
        foreach (var c in q.GetComponentsInChildren<PQSCity>(true))
        {
            float size = 0; foreach (var r in c.GetComponentsInChildren<Renderer>(true)) size = Mathf.Max(size, (r.bounds.center - c.transform.position).magnitude + r.bounds.extents.magnitude);
            s.AppendLine(string.Format(C, "PQSCity;{0};{1};active {2};enabled {3};toSphere {4};toSurface {5};addSurfaceHeight {6};radiusOffset {7:F2};reorient {8};ground {9:F2};size {10:F0};order {11}", c.name, At(b, c.repositionRadial), c.gameObject.activeSelf, c.modEnabled, c.repositionToSphere, c.repositionToSphereSurface, c.repositionToSphereSurfaceAddHeight, c.repositionRadiusOffset, c.reorientToSphere, ground(c.repositionRadial), size, c.order));
        }
        foreach (var c in q.GetComponentsInChildren<PQSCity2>(true)) s.AppendLine(string.Format(C, "PQSCity2;{0};{1:F5},{2:F5};active {3};enabled {4};snapToSurface {5};snapHeightOffset {6:F2};alt {7:F2};ground {8:F2}", c.name, c.lat, c.lon, c.gameObject.activeSelf, c.modEnabled, c.snapToSurface, c.snapHeightOffset, c.alt, ground(b.GetRelSurfaceNVector(c.lat, c.lon))));
        foreach (var c in q.GetComponentsInChildren<PQSMod>(true)) s.AppendLine("Mod;" + c.GetType().Name + ";" + c.name + ";order " + c.order + ";enabled " + c.modEnabled + ";" + c.gameObject.activeSelf);
        s.AppendLine("maxLevel " + q.maxLevel + " min " + q.minLevel + " thresholds " + string.Join(",", q.subdivisionThresholds.Select(x => x.ToString("G5", C)).ToArray()));
        File.WriteAllText(Path.Combine(KSPUtil.ApplicationRootPath, "Cities.txt"), s.ToString());
        const int N = 400; using (var w = new BinaryWriter(File.Create(Path.Combine(KSPUtil.ApplicationRootPath, "CitiesGround.f32"))))
            for (int j = 0; j < N; j++) for (int i = 0; i < N; i++) w.Write((float)ground(b.GetRelSurfaceNVector(-.0972 + (j - 199.5) * 50 / 1.5e6 * 180 / System.Math.PI, -74.5577 + (i - 199.5) * 50 / 1.5e6 * 180 / System.Math.PI)));
        Debug.Log("[Cities] written");
    }
}

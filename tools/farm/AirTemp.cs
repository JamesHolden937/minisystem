// Farm only: writes every body's air temperature curves, as the running game has them, and a table of them, to AirTemp.txt in the game folder at the main menu. Built and read by airTemp.py.
// The game (FlightIntegrator): temperature = curve(height) + sunMult(height) * (latBias(lat) + latSunMult(lat) * sun), sun = 0 at the coldest hour .. 1 at the warmest.
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;

[KSPAddon(KSPAddon.Startup.MainMenu, true)]
public class AirTemp : MonoBehaviour
{
    static readonly CultureInfo C = CultureInfo.InvariantCulture;
    static void Row(StringBuilder s, string body, string what, FloatCurve c, float a, float b, int n)
    {
        s.Append(body + "," + what);
        for (int i = 0; i <= n; i++) s.Append("," + c.Evaluate(a + (b - a) * i / n).ToString("G6", C));
        s.AppendLine();
    }
    void Start()
    {
        var s = new StringBuilder();
        foreach (var b in FlightGlobals.Bodies)
        {
            if (!b.atmosphere) continue;
            s.AppendLine(b.bodyName + ",info,radius," + b.Radius.ToString("G9", C) + ",depth," + b.atmosphereDepth.ToString("G9", C) + ",seaLevel," + b.atmosphereTemperatureSeaLevel.ToString("G6", C)
                + ",useCurve," + b.atmosphereUseTemperatureCurve + ",normalized," + b.atmosphereTemperatureCurveIsNormalized + ",molarMass," + b.atmosphereMolarMass.ToString("G6", C));
            float top = b.atmosphereTemperatureCurveIsNormalized ? 20000f / (float)b.atmosphereDepth : 20000f;     // to 20 km, a row every 100 m
            Row(s, b.bodyName, "height", b.atmosphereTemperatureCurve, 0, top, 200);
            Row(s, b.bodyName, "pressure", b.atmospherePressureCurve, 0, b.atmospherePressureCurveIsNormalized ? top : 20000f, 200);     // kPa
            Row(s, b.bodyName, "sunMult", b.atmosphereTemperatureSunMultCurve, 0, 20000f, 200);
            Row(s, b.bodyName, "latBias", b.latitudeTemperatureBiasCurve, 0, 90, 90);                              // a value for every degree
            Row(s, b.bodyName, "latSunMult", b.latitudeTemperatureSunMultCurve, 0, 90, 90);
            Row(s, b.bodyName, "axialBias", b.axialTemperatureSunBiasCurve, 0, 360, 4);
            Row(s, b.bodyName, "axialSunMult", b.axialTemperatureSunMultCurve, 0, 90, 3);
        }
        File.WriteAllText(Path.Combine(KSPUtil.ApplicationRootPath, "AirTemp.txt"), s.ToString());
        Debug.Log("[AirTemp] written");
    }
}

// Samples every body's PQS (height + vertex colour) on an equirectangular grid and writes raw files.
// Same sampling as Kopernicus' PlanetTextureExporter (Kittopia), but headless and unquantised.
// Config: GameData/MiniBake/bake.txt, one "Body resolution" per line. Output: <KSP>/PluginData/MiniBake/
using System;
using System.Collections;
using System.IO;
using System.Reflection;
using UnityEngine;

[KSPAddon(KSPAddon.Startup.EveryScene, false)]
public class MiniBake : MonoBehaviour
{
    static bool started;
    void Start()
    {

        var sc = HighLogic.LoadedScene;
        if (sc != GameScenes.SPACECENTER && sc != GameScenes.FLIGHT) return;

        StartCoroutine(Run(sc == GameScenes.FLIGHT));
    }

    IEnumerator Run(bool flight)
    {
        string root = KSPUtil.ApplicationRootPath;
        string cfg = root + "GameData/MiniBake/" + (flight ? "bakeFlight.txt" : "bake.txt");
        string outDir = root + "PluginData/MiniBake/";
        Directory.CreateDirectory(outDir);
        if (!File.Exists(cfg)) { Debug.Log("[MiniBake] no bake.txt"); yield break; }
        yield return new WaitForSeconds(flight ? 20f : 5f);
        foreach (string line in File.ReadAllLines(cfg))
        {
            string[] p = line.Trim().Split(' ');
            if (p.Length < 2) continue;
            CelestialBody body = FlightGlobals.Bodies.Find(b => b.name == p[0]);
            if (flight && body != FlightGlobals.currentMainBody) { Debug.Log("[MiniBake] not at " + p[0]); continue; }
            int res = int.Parse(p[1]);
            if (body == null || body.pqsController == null) { Debug.Log("[MiniBake] skip " + p[0]); continue; }
            yield return Bake(body, res, outDir);
        }
        Debug.Log("[MiniBake] ALL DONE");
        File.WriteAllText(outDir + (flight ? "DONEFLIGHT" : "DONE"), "ok");
    }

    IEnumerator Bake(CelestialBody body, int res, string outDir)
    {
        PQS pqs = body.pqsController;
        DateTime t0 = DateTime.Now;
        pqs.SetupExternalRender();
        var hFn = (Action<PQS.VertexBuildData, bool>)Delegate.CreateDelegate(typeof(Action<PQS.VertexBuildData, bool>), pqs,
            typeof(PQS).GetMethod("Mod_OnVertexBuildHeight", BindingFlags.NonPublic | BindingFlags.Instance));
        var vFn = (Action<PQS.VertexBuildData>)Delegate.CreateDelegate(typeof(Action<PQS.VertexBuildData>), pqs,
            typeof(PQS).GetMethod("Mod_OnVertexBuild", BindingFlags.NonPublic | BindingFlags.Instance));
        pqs.enabled = false;
        int w = res, h = res / 2;
        float[] hs = new float[w * h];
        byte[] cs = new byte[w * h * 4];
        PQS.VertexBuildData data = new PQS.VertexBuildData();
        for (int y = 0; y < h; y++)
        {
            for (int x = 0; x < w; x++)
            {
                data.directionFromCenter = QuaternionD.AngleAxis(360d / w * x, Vector3d.up) *
                    QuaternionD.AngleAxis(90d - 180d / (w / 2f) * y, Vector3d.right) * Vector3d.forward;
                data.vertHeight = pqs.radius;
                hFn(data, true);
                vFn(data);
                int i = y * w + x;
                hs[i] = (float)(data.vertHeight - pqs.radius);
                Color32 c = data.vertColor;
                cs[i * 4] = c.r; cs[i * 4 + 1] = c.g; cs[i * 4 + 2] = c.b; cs[i * 4 + 3] = c.a;
            }
            if (y % 16 == 0) yield return null;
            if (y % 256 == 0) Debug.Log("[MiniBake] " + body.name + " row " + y + "/" + h);
        }
        pqs.enabled = true;
        pqs.CloseExternalRender();
        byte[] hb = new byte[hs.Length * 4];
        Buffer.BlockCopy(hs, 0, hb, 0, hb.Length);
        File.WriteAllBytes(outDir + body.name + ".h32", hb);
        File.WriteAllBytes(outDir + body.name + ".rgba", cs);
        File.WriteAllText(outDir + body.name + ".json", string.Format(System.Globalization.CultureInfo.InvariantCulture,
            "{{\"w\":{0},\"h\":{1},\"radius\":{2},\"mapOcean\":{3},\"oceanHeight\":{4},\"oceanColor\":[{5},{6},{7}]}}",
            w, h, pqs.radius, pqs.mapOcean ? 1 : 0, pqs.mapOceanHeight,
            pqs.mapOceanColor.r, pqs.mapOceanColor.g, pqs.mapOceanColor.b));
        Debug.Log("[MiniBake] " + body.name + " done in " + (DateTime.Now - t0).TotalSeconds + " s");
    }
}

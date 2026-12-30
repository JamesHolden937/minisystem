// Pictures out of the user's installed Parallax for the lab (never into git): PICS = BUNDLE|part of a name,..  -> LAB_OUT/<name>.png
using System; using System.IO; using System.Linq; using UnityEngine;
public static class Pics
{
    public static void Run()
    {
        foreach (var job in Environment.GetEnvironmentVariable("PICS").Split(';'))
        {
            var p = job.Split('|'); var b = AssetBundle.LoadFromFile(p[0]); var want = p[1].Split(','); foreach (var n in b.GetAllAssetNames().Where(x => want.Any(w => x.EndsWith(w))))
            {
                var t = b.LoadAsset<Texture>(n); var r = new RenderTexture(t.width, t.height, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear); Graphics.Blit(t, r); RenderTexture.active = r; var o = new Texture2D(t.width, t.height, TextureFormat.RGBA32, false, true); o.ReadPixels(new Rect(0, 0, t.width, t.height), 0, 0); o.Apply();
                File.WriteAllBytes(Environment.GetEnvironmentVariable("LAB_OUT") + "/" + (p.Length > 2 ? p[2] : "") + Path.GetFileNameWithoutExtension(n) + ".png", o.EncodeToPNG()); Debug.Log("LAB " + n + " " + t.width + " x " + t.height + " " + (t as Texture2D)?.format);
            }
            b.Unload(true);
        }
    }
}

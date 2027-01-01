using System.IO; using UnityEditor; using UnityEngine;
public class Import : AssetPostprocessor
{   // our pictures: colour + height, slopes + gloss + open sky, all plain numbers (the game works in gamma space)
    void OnPreprocessTexture() { var t = (TextureImporter)assetImporter; t.sRGBTexture = false; t.alphaIsTransparency = false; t.mipmapEnabled = true; t.anisoLevel = 8; t.filterMode = FilterMode.Trilinear; t.wrapMode = TextureWrapMode.Repeat; t.maxTextureSize = 4096; t.SetPlatformTextureSettings(new TextureImporterPlatformSettings { name = "Standalone", overridden = true, format = TextureImporterFormat.BC7, maxTextureSize = 4096, compressionQuality = 50 }); if (assetPath.EndsWith("lines.png") || assetPath.EndsWith("params.png")) { t.mipmapEnabled = false; t.filterMode = FilterMode.Bilinear; t.SetPlatformTextureSettings(new TextureImporterPlatformSettings { name = "Standalone", overridden = true, format = TextureImporterFormat.RGBA32, maxTextureSize = 4096 }); } }
}
public static class Build
{
    public static void Run()
    {
        var o = BuildAssetBundleOptions.ForceRebuildAssetBundle; string what = System.Environment.GetEnvironmentVariable("WHAT");
        var b = what == "pictures" ? new AssetBundleBuild { assetBundleName = "pictures.bundle", assetNames = new[] { "Assets/rock_a.png", "Assets/rock_b.png", "Assets/meadow_a.png", "Assets/meadow_b.png", "Assets/cliff_a.png", "Assets/cliff_b.png", "Assets/turf_a.png", "Assets/turf_b.png", "Assets/lines.png", "Assets/params.png", "Assets/meta.txt" } } : new AssetBundleBuild { assetBundleName = "ground.bundle", assetNames = new[] { "Assets/Ground.shader", "Assets/Grass.shader", "Assets/Tiles.compute" } };
        BuildPipeline.BuildAssetBundles("Out", new[] { b }, o, BuildTarget.StandaloneWindows64);
    }
}

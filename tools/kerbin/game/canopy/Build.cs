using UnityEditor;
public static class Build
{
    public static void Run()
    {
        var b = new AssetBundleBuild { assetBundleName = "canopy.bundle", assetNames = new[] { "Assets/Canopy.shader", "Assets/Ice.shader" } };
        BuildPipeline.BuildAssetBundles("Out", new[] { b }, BuildAssetBundleOptions.ForceRebuildAssetBundle, BuildTarget.StandaloneWindows64);
    }
}

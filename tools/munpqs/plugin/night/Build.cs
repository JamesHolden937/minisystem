using UnityEditor;
public static class Build
{
    public static void Run()
    {
        var b = new AssetBundleBuild { assetBundleName = "night.bundle", assetNames = new[] { "Assets/NightShadow.shader" } };
        BuildPipeline.BuildAssetBundles("Out", new[] { b }, BuildAssetBundleOptions.ForceRebuildAssetBundle, BuildTarget.StandaloneWindows64);
    }
}

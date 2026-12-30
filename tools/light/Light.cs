// Three fixes to the light in flight, on the camera that draws the craft and the land:
//   Contact: short shadows where things touch (legs, grass, rocks, parts), finer than the shadow map; marched through the depth buffer towards the Sun and multiplied into the Sun's own shadow mask, so they
//     dim sunlight only, as clouds' shadows do.
//   Bounce: light that lit surfaces throw on others, and sky light kept out where they stand in the way (only what is on the screen). After the lights, before haze and clouds. Deferred's own sky light already
//     holds the ground's colour as a whole (its probe sees the land), so what a neighbour covers is taken out of it before the neighbour's light goes in: nothing is counted twice.
//   Eye: our TUFX look Natural may open further in air (storms, dusk) than in space, where a small lit craft before black burned out.
// Build: tools/light/build.sh
using System; using System.IO; using System.Linq; using UnityEngine; using UnityEngine.Rendering; using UnityEngine.Rendering.PostProcessing;
[assembly: KSPAssembly("MiniSystemLight", 1, 0)]
namespace MiniSystem
{
    [KSPAddon(KSPAddon.Startup.MainMenu, true)]
    public class Lights : MonoBehaviour
    {
        public static bool Contact = true, Bounce = true, Eye = true; public static int Show;                       // Show: test only, 1 the bounce alone, 2 the cover alone
        public static float Shade = .85f, Reach = .05f, Thick = .02f, Power = 1, Occlude = 1, MostAir = 6, MostSpace = 3.2f;
        static readonly int far = Shader.PropertyToID("_MSFar"), half = Shader.PropertyToID("_MSHalf"), lit = Shader.PropertyToID("_MSLit"), one = Shader.PropertyToID("_MSBounceA"), two = Shader.PropertyToID("_MSBounceB"), bounce = Shader.PropertyToID("_MSBounce"), own = Shader.PropertyToID("_MSOwn"), normal = Shader.PropertyToID("_MSNormal");
        Material material; CommandBuffer shadow, light; Camera on; Light sun; int wide, high; ReflectionProbe probe; float looked;

        void Start()
        {
            DontDestroyOnLoad(this); string file = Path.GetFullPath(Path.Combine(KSPUtil.ApplicationRootPath, "GameData/MiniSystem/PluginData/light.bundle")); var bundle = File.Exists(file) ? AssetBundle.LoadFromFile(file) : null;
            Shader shader = bundle == null ? null : bundle.LoadAllAssets<Shader>()[0]; if (bundle != null) bundle.Unload(false);
            if (shader == null || !shader.isSupported) { Debug.LogError("[MiniSystem] light shader NOT loaded: no contact shadows, no bounce light"); return; }
            material = new Material(shader); shadow = new CommandBuffer { name = "MiniSystem contact shadows" }; light = new CommandBuffer { name = "MiniSystem bounce light" };
            Camera.onPreCull += Early; Camera.onPreRender += Before; Camera.onPostRender += After; Debug.Log("[MiniSystem] light ready");
        }
        void OnDestroy() { Camera.onPreCull -= Early; Camera.onPreRender -= Before; Camera.onPostRender -= After; Off(); }
        void Off() { if (sun != null) sun.RemoveCommandBuffer(LightEvent.AfterScreenspaceMask, shadow); sun = null; if (on != null) on.RemoveCommandBuffer(CameraEvent.AfterLighting, light); on = null; }
        static bool Ours(Camera c) => HighLogic.LoadedSceneIsFlight && FlightCamera.fetch != null && c == FlightCamera.fetch.mainCamera && c.actualRenderingPath == RenderingPath.DeferredShading;

        static void Full(CommandBuffer b, Material m, int pass) => b.DrawProcedural(Matrix4x4.identity, m, pass, MeshTopology.Triangles, 3);
        void Early(Camera c)                               // the Sun's light has no camera of its own: its commands are there only while this camera draws
        {
            if (!Ours(c)) return; Off(); if (MapView.MapIsEnabled) return;
            if (Contact && Sun.Instance != null && Sun.Instance.sunLight != null) { sun = Sun.Instance.sunLight; shadow.Clear(); shadow.SetGlobalTexture(normal, BuiltinRenderTextureType.GBuffer2); Full(shadow, material, 0); sun.AddCommandBuffer(LightEvent.AfterScreenspaceMask, shadow); }
            if (Bounce) { on = c; c.AddCommandBuffer(CameraEvent.AfterLighting, light); }
        }
        void After(Camera c) { if (Ours(c)) Off(); }

        void Before(Camera c)
        {
            if (!Ours(c)) return; var t = c.targetTexture; wide = t != null ? t.width : c.scaledPixelWidth; high = t != null ? t.height : c.scaledPixelHeight;
            Matrix4x4 p = c.projectionMatrix, g = GL.GetGPUProjectionMatrix(p, false); material.SetVector("_Ray", new Vector4(1 / p.m00, 1 / p.m11, p.m02 / p.m00, p.m12 / p.m11)); material.SetVector("_Z", new Vector2(g.m23, g.m22)); material.SetVector("_Size", new Vector4(wide, high, 1f / wide, 1f / high));
            material.SetMatrix("_ToView", c.worldToCameraMatrix); material.SetFloat("_Frame", Time.frameCount % 64); material.SetFloat("_Shade", Shade); material.SetFloat("_Reach", Reach); material.SetFloat("_Thick", Thick); material.SetFloat("_Power", Power); material.SetFloat("_Occlude", Occlude); material.SetInt("_Show", Show);
            if (Sun.Instance != null && Sun.Instance.sunLight != null) material.SetVector("_SunView", c.worldToCameraMatrix.MultiplyVector(-Sun.Instance.sunLight.transform.forward).normalized);
            if (on == null) return; if (probe == null || !probe.isActiveAndEnabled) probe = FindObjectsOfType<ReflectionProbe>().FirstOrDefault(x => x.isActiveAndEnabled && x.texture != null); material.SetTexture("_MSProbe", probe != null ? probe.texture : null); material.SetFloat("_Occlude", probe != null ? Occlude : 0);
            var b = light; b.Clear(); int w = wide / 2, h = high / 2; b.GetTemporaryRT(lit, wide, high, 0, FilterMode.Point, RenderTextureFormat.ARGBHalf); b.GetTemporaryRT(far, w, h, 0, FilterMode.Point, RenderTextureFormat.RFloat);
            b.GetTemporaryRT(half, new RenderTextureDescriptor(w, h, RenderTextureFormat.ARGBHalf, 0) { useMipMap = true, autoGenerateMips = true }, FilterMode.Trilinear); b.GetTemporaryRT(one, w, h, 0, FilterMode.Point, RenderTextureFormat.ARGBHalf); b.GetTemporaryRT(two, w, h, 0, FilterMode.Point, RenderTextureFormat.ARGBHalf);
            b.SetGlobalTexture(own, BuiltinRenderTextureType.GBuffer0); b.SetGlobalTexture(normal, BuiltinRenderTextureType.GBuffer2); b.CopyTexture(BuiltinRenderTextureType.CameraTarget, lit); b.SetGlobalTexture(lit, lit);
            b.SetRenderTarget(half); Full(b, material, 1); b.SetRenderTarget(far); Full(b, material, 2); b.SetGlobalTexture(half, half); b.SetGlobalTexture(far, far);
            b.SetRenderTarget(one); Full(b, material, 3); b.SetGlobalTexture(bounce, one); b.SetRenderTarget(two); Full(b, material, 4); b.SetGlobalTexture(bounce, two); b.SetRenderTarget(one); Full(b, material, 5); b.SetGlobalTexture(bounce, one);
            b.SetRenderTarget(BuiltinRenderTextureType.CameraTarget); Full(b, material, 6); foreach (int x in new[] { lit, far, half, one, two }) b.ReleaseTemporaryRT(x);
        }

        void Update() { if (!Eye || !HighLogic.LoadedSceneIsFlight || Time.unscaledTime < looked) return; looked = Time.unscaledTime + .5f; try { Open(); } catch (Exception e) { Eye = false; Debug.LogError("[MiniSystem] the eye's limits stay as they are: " + e); } }
        static void Open()
        {
            var body = FlightGlobals.currentMainBody; if (body == null || FlightCamera.fetch == null) return; double height = FlightGlobals.getAltitudeAtPos((Vector3d)FlightCamera.fetch.mainCamera.transform.position, body), air = body.atmosphere ? body.GetPressure(height) / 101.325 : 0;
            float most = Mathf.Lerp(MostSpace, MostAir, Mathf.Clamp01((float)air * 5));
            foreach (var x in Resources.FindObjectsOfTypeAll<AutoExposure>()) if (Mathf.Abs(x.keyValue.value - .6f) < .001f && x.filtering.value == new Vector2(85, 98)) x.minLuminance.value = Mathf.Log(.6f / most, 2);        // only our own look
        }
    }
}

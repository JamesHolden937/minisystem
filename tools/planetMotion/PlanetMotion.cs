// Tells temporal anti-aliasing (DLSS, TAA, FSR, XeSS) how the planet's surface moves. Above 5 m/s KSP holds the craft still and moves the planet past it (Krakensbane). Terrain tiles report that motion themselves,
// but Parallax draws its trees and grass with Graphics.DrawMeshInstancedIndirect, which reports none: DLSS took them for standing still and smeared every tree in flight. So everything solid that is not craft
// gets its motion from its depth and the planet's movement since the last frame: one triangle over the screen, before Retooled gathers the motion. Craft are told apart by a box round each (Unity's own motion stays
// there); a stencil mark cannot do it, Unity overrides the shaders' own while it draws the deferred geometry.
using System.Collections.Generic; using System.IO; using UnityEngine; using UnityEngine.Rendering;
[assembly: KSPAssembly("MiniSystemPlanetMotion", 1, 0)]
namespace MiniSystem
{
    [KSPAddon(KSPAddon.Startup.MainMenu, true)]
    public class PlanetMotion : MonoBehaviour
    {
        public static bool On = true, Debug_;              // Debug_: paint the pixels it covers
        const int Most = 8; const float Again = 3, Margin = .5f;            // craft boxes; measured again after so many s (gear, robotics); m round the craft
        static readonly int clipToView = Shader.PropertyToID("_ClipToView"), viewToClip = Shader.PropertyToID("_ViewToClip"), viewToOld = Shader.PropertyToID("_ViewToOldClip"), viewToCraft = Shader.PropertyToID("_ViewToCraft"), crafts = Shader.PropertyToID("_Crafts");
        class Box { public int parts; public float time; public Bounds b; }
        readonly Dictionary<Vessel, Box> boxes = new Dictionary<Vessel, Box>(); readonly Matrix4x4[] toCraft = new Matrix4x4[Most];
        Material material; CommandBuffer commands; Camera on; bool painted; Matrix4x4 oldClip; Vector3d oldPlace; double oldAngle; CelestialBody oldBody; int oldFrame = -1;

        void Start()
        {
            DontDestroyOnLoad(this); string file = Path.GetFullPath(Path.Combine(KSPUtil.ApplicationRootPath, "GameData/MiniSystem/PluginData/motion.bundle")); var bundle = File.Exists(file) ? AssetBundle.LoadFromFile(file) : null;
            Shader shader = bundle == null ? null : bundle.LoadAllAssets<Shader>()[0]; if (bundle != null) bundle.Unload(false);
            if (shader == null || !shader.isSupported) { Debug.LogError("[MiniSystem] planet motion shader NOT loaded: trees will blur in flight under DLSS and TAA"); return; }
            material = new Material(shader); commands = new CommandBuffer { name = "MiniSystem planet motion" }; Camera.onPreRender += Before; Debug.Log("[MiniSystem] planet motion ready");
        }
        void OnDestroy() { Camera.onPreRender -= Before; Off(); }
        void Off() { if (on != null) on.RemoveCommandBuffer(CameraEvent.AfterForwardAlpha, commands); on = null; }

        static Bounds Measure(Vessel v)                    // of the solid parts, along the craft's own axes
        {
            Matrix4x4 to = v.transform.worldToLocalMatrix; var b = new Bounds(); bool any = false;
            foreach (Part p in v.parts)
            {
                if (p == null) continue;
                foreach (Renderer r in p.FindModelRenderersCached())
                {
                    if (r == null || !r.enabled || r.gameObject.layer == 1 || r.sharedMaterial == null || r.sharedMaterial.renderQueue > 2500) continue;          // plumes are no hull
                    Vector3 c = to.MultiplyPoint3x4(r.bounds.center); float e = r.bounds.extents.magnitude; var one = new Bounds(c, Vector3.one * 2 * e); if (any) b.Encapsulate(one); else { b = one; any = true; }
                }
            }
            b.Expand(2 * Margin); return b;
        }
        int Crafts(Camera c)
        {
            int n = 0; Vector3 eye = c.transform.position; List<Vessel> all = FlightGlobals.VesselsLoaded; if (boxes.Count > all.Count + 8) boxes.Clear();
            for (int pass = 0; pass < 2; pass++)            // the craft flown first, then the others as they come
                foreach (Vessel v in all)
                {
                    if (v == null || (v == FlightGlobals.ActiveVessel) != (pass == 0) || n == Most || (v.transform.position - eye).sqrMagnitude > 9e6f) continue;
                    if (!boxes.TryGetValue(v, out Box x)) boxes[v] = x = new Box(); if (x.parts != v.parts.Count || Time.time - x.time > Again || Time.time < x.time) { x.b = Measure(v); x.parts = v.parts.Count; x.time = Time.time; }
                    Vector3 e = x.b.extents; toCraft[n++] = Matrix4x4.Scale(new Vector3(1 / e.x, 1 / e.y, 1 / e.z)) * Matrix4x4.Translate(-x.b.center) * v.transform.worldToLocalMatrix * c.cameraToWorldMatrix;
                }
            return n;
        }

        void Before(Camera c)
        {
            if (!HighLogic.LoadedSceneIsFlight) { if (!ReferenceEquals(on, null)) Off(); return; }
            if (FlightCamera.fetch == null || c != FlightCamera.fetch.mainCamera) return;
            CelestialBody body = FlightGlobals.currentMainBody; bool want = On && body != null && (c.depthTextureMode & DepthTextureMode.MotionVectors) != 0; if (!want) { Off(); oldFrame = -1; return; }
            if (on != c || painted != Debug_)
            {
                Off(); painted = Debug_; commands.Clear(); commands.SetRenderTarget(painted ? BuiltinRenderTextureType.CameraTarget : BuiltinRenderTextureType.MotionVectors);
                commands.DrawProcedural(Matrix4x4.identity, material, painted ? 1 : 0, MeshTopology.Triangles, 3); commands.SetRenderTarget(BuiltinRenderTextureType.CameraTarget);
                c.AddCommandBuffer(CameraEvent.AfterForwardAlpha, commands); on = c;               // Retooled adds its own to the same event anew each frame, so it comes after this one
            }
            material.SetInt(crafts, Crafts(c)); material.SetMatrixArray(viewToCraft, toCraft);
            // the depth was drawn with the shaken projection, motion is measured without the shake
            Matrix4x4 still = GL.GetGPUProjectionMatrix(c.nonJitteredProjectionMatrix, false), view = c.worldToCameraMatrix, old = still; Vector3d place = body.position; double angle = body.directRotAngle;
            if (oldFrame == Time.frameCount - 1 && oldBody == body)
            {
                QuaternionD turn = QuaternionD.AngleAxis(oldAngle - angle, Vector3d.down); Vector3 shift = (Vector3)(oldPlace - turn * place);            // in doubles: the planet's middle is 1500 km away
                old = oldClip * Matrix4x4.TRS(shift, (Quaternion)turn, Vector3.one) * c.cameraToWorldMatrix;
            }
            material.SetMatrix(clipToView, GL.GetGPUProjectionMatrix(c.projectionMatrix, false).inverse); material.SetMatrix(viewToClip, still); material.SetMatrix(viewToOld, old);
            oldClip = still * view; oldPlace = place; oldAngle = angle; oldBody = body; oldFrame = Time.frameCount;
        }
    }
}

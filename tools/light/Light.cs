// The eye of our TUFX look Natural (GameData/MiniSystem/MiniSystem-Natural.cfg) may open further in air than in space. Storms and dusk need 6x to be seen as an eye sees them; a small lit craft before black space burns out
// beyond about 3x, and a TUFX profile has one limit for both. Twice a second the limit in the look is set by the air pressure at the camera. No other look is touched. Build: tools/light/build.sh
// Contact shadows and bounce light were here for a day: `git log -- tools/light`, notes/lighting.md.
using System; using UnityEngine; using UnityEngine.Rendering.PostProcessing;
[assembly: KSPAssembly("MiniSystemLight", 1, 0)]
namespace MiniSystem
{
    [KSPAddon(KSPAddon.Startup.Flight, false)]
    public class Eye : MonoBehaviour
    {
        public static float InAir = 6, InSpace = 3.2f; public static string Now = "";
        const float KEY = .6f; static readonly Vector2 LOOKS_AT = new Vector2(85, 98);       // these two mark our look
        void Start() { InvokeRepeating(nameof(Look), 1, .5f); }
        void Look()
        {
            try
            {
                CelestialBody body = FlightGlobals.currentMainBody; if (body == null || FlightCamera.fetch == null) return;
                double height = FlightGlobals.getAltitudeAtPos((Vector3d)FlightCamera.fetch.mainCamera.transform.position, body), air = body.atmosphere ? body.GetPressure(height) / 101.325 : 0;
                float most = Mathf.Lerp(InSpace, InAir, Mathf.Clamp01((float)air * 5)); int n = 0;
                foreach (AutoExposure x in Resources.FindObjectsOfTypeAll<AutoExposure>()) if (Mathf.Abs(x.keyValue.value - KEY) < .001f && (x.filtering.value - LOOKS_AT).sqrMagnitude < .01f) { x.minLuminance.value = Mathf.Log(KEY / most, 2); n++; }
                Now = n + " looks, at most " + most.ToString("F2") + "x";
            }
            catch (Exception e) { CancelInvoke(); Debug.LogError("[MiniSystem] the eye's limit stays as it is: " + e); }
        }
    }
}

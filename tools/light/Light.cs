// The eye of our TUFX look Natural (GameData/MiniSystem/MiniSystem-Natural.cfg) may open further in air than in space. Storms and dusk need 6x to be seen as an eye sees them; a small lit craft before black space burns out
// beyond about 3x, and a TUFX profile has one limit for both. Twice a second the limit in the look is set by the air pressure at the camera; in map view and the
// tracking station it is 1x (daylight): a planet small on black space would burn out, and the air is where the craft is, not where the map looks from. The limit stays in the profile from scene to scene, so the space center sets the sea level's again. No other look is touched. Build: tools/light/build.sh
// Contact shadows and bounce light were here for a day: `git log -- tools/light`, notes/lighting.md.
using System; using UnityEngine; using UnityEngine.Rendering.PostProcessing;
[assembly: KSPAssembly("MiniSystemLight", 1, 0)]
namespace MiniSystem
{
    [KSPAddon(KSPAddon.Startup.Flight, false)]
    public class Eye : MonoBehaviour
    {
        public static float InAir = 6, InSpace = 3.2f, OnMap = 1; public static string Now = "";
        const float KEY = .6f; static readonly Vector2 LOOKS_AT = new Vector2(85, 98);       // these two mark our look
        protected void Start() { InvokeRepeating(nameof(Look), 1, .5f); }
        void Look()
        {
            try
            {
                bool map = HighLogic.LoadedScene == GameScenes.TRACKSTATION || MapView.MapIsEnabled; double air = 0;
                if (HighLogic.LoadedScene == GameScenes.SPACECENTER) air = 1;                     // sea level on Kerbin; without this it keeps the station's 1x
                else if (!map)
                {
                    CelestialBody body = FlightGlobals.currentMainBody; if (body == null || FlightCamera.fetch == null) return;
                    if (body.atmosphere) air = body.GetPressure(FlightGlobals.getAltitudeAtPos((Vector3d)FlightCamera.fetch.mainCamera.transform.position, body)) / 101.325;
                }
                float most = map ? OnMap : Mathf.Lerp(InSpace, InAir, Mathf.Clamp01((float)air * 5)); int n = 0;
                foreach (AutoExposure x in Resources.FindObjectsOfTypeAll<AutoExposure>()) if (Mathf.Abs(x.keyValue.value - KEY) < .001f && (x.filtering.value - LOOKS_AT).sqrMagnitude < .01f) { x.minLuminance.value = Mathf.Log(KEY / most, 2); n++; }
                Now = n + " looks, at most " + most.ToString("F2") + "x";
            }
            catch (Exception e) { CancelInvoke(); Debug.LogError("[MiniSystem] the eye's limit stays as it is: " + e); }
        }
    }

    [KSPAddon(KSPAddon.Startup.TrackingStation, false)]
    public class EyeAtTrackingStation : Eye { }

    [KSPAddon(KSPAddon.Startup.SpaceCentre, false)]
    public class EyeAtSpaceCenter : Eye { }
}

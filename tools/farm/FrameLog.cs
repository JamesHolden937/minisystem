// Farm only: writes the frame times of every 5 s to KSP.log as "[FrameLog] frames mean 99% worst" (ms). For munTour.py low.
//   mcs -target:library -out:DIR/FrameLog.dll -r:stockref/Assembly-CSharp.dll -r:UnityEngine.dll -r:UnityEngine.CoreModule.dll FrameLog.cs, into the instance's GameData/FarmAgent/ (a folder of its own makes the farm take it for an unknown mod set)
using System.Collections.Generic;
using UnityEngine;
[KSPAddon(KSPAddon.Startup.Flight, false)]
public class FrameLog : MonoBehaviour
{
    readonly List<float> t = new List<float>(); float sum;
    void Update()
    {
        float d = Time.unscaledDeltaTime * 1000; t.Add(d); sum += d; if (sum < 5000) return;
        t.Sort(); Debug.Log($"[FrameLog] {t.Count} {sum / t.Count:F2} {t[(int)(t.Count * 0.99f)]:F1} {t[t.Count - 1]:F1}"); t.Clear(); sum = 0;
    }
}

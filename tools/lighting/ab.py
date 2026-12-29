"""ab.py VIEW ELEVATION LOOK..: one paused place, every look. Sheet and numbers in logs/lighting/ab."""
import sys, os, subprocess, time, math, lightLab as L, scout as S, looks as K
G = dict(GradingMode="HighDefinitionRange")
AE = lambda key, lo, hi, a=50, b=95: dict(AutoExposure=dict(Filtering=f"{a},{b}", MinLuminance=lo, MaxLuminance=hi, KeyValue=key, EyeAdaption="Progressive", SpeedUp=2, SpeedDown=1))
AO = dict(AmbientOcclusion=dict(Intensity=1, ThicknessModifier=1.5)); B = lambda i, t: dict(Bloom=dict(Intensity=i, Threshold=t, SoftKnee=.5))
LOOKS = {"vision": (False, K.VISION), "visionHDR": (True, K.VISION), "visionNoAO": (False, K.mix(K.VISION, AmbientOcclusion=None)),
  "neutral": (True, dict(ColorGrading=dict(G, Tonemapper="Neutral"), **AO)), "aces": (True, dict(ColorGrading=dict(G, Tonemapper="ACES"), **AO)), "none": (True, dict(ColorGrading=dict(G, Tonemapper="None"), **AO)),
  "neutralAE": (True, dict(ColorGrading=dict(G, Tonemapper="Neutral"), **AO, **AE(.5, -2, 1)))}
CU = lambda toe=.0, sl=.0, ss=.0, **k: dict(ColorGrading=dict(G, Tonemapper="Custom", ToneCurveToeStrength=toe, ToneCurveToeLength=.3, ToneCurveShoulderStrength=ss, ToneCurveShoulderLength=sl, ToneCurveShoulderAngle=.0, ToneCurveGamma=1, **k))
LOOKS.update(noneAE=(True, dict(LOOKS["none"][1], **AE(.45, -3, 0))), customAE=(True, dict(CU(.2, .5, .5), **AO, **AE(.45, -3, 0))), acesAE=(True, dict(ColorGrading=dict(G, Tonemapper="ACES", PostExposure=.6), **AO, **AE(.45, -3, 0))), noneNoAO=(True, dict(ColorGrading=dict(G, Tonemapper="None"))))
import math as m_
def exposure(key, most, a=60, b=97): return dict(AutoExposure=dict(Filtering=f"{a},{b}", MinLuminance=round(m_.log2(key / most), 3), MaxLuminance=round(m_.log2(key), 3), KeyValue=key, EyeAdaption="Progressive", SpeedUp=2, SpeedDown=1))     # 1x in daylight, up to `most` in the dark
CV = lambda toe, ss, sl, **k: dict(ColorGrading=dict(G, Tonemapper="Custom", ToneCurveToeStrength=toe, ToneCurveToeLength=.4, ToneCurveShoulderStrength=ss, ToneCurveShoulderLength=sl, ToneCurveShoulderAngle=.3, ToneCurveGamma=1, **k))
LOOKS.update(
 natural=(True, dict(CV(.08, 1.0, .6, Tint=6, Saturation=8, Contrast=5, PostExposure=.32), AmbientOcclusion=dict(Intensity=.7, ThicknessModifier=1.3), **B(.35, 1.25), **exposure(.3, 3.2, 65, 97))),
 filmic=(True, dict(ColorGrading=dict(G, Tonemapper="ACES", PostExposure=.8, Tint=6, Saturation=2, Contrast=-6), AmbientOcclusion=dict(Intensity=.7, ThicknessModifier=1.3), **B(.5, 1.25), **exposure(.3, 3.2, 65, 97))),
 cinematic=(True, dict(CV(.18, 1.0, .6, Temperature=5, Tint=7, Saturation=12, Contrast=11, PostExposure=.32), AmbientOcclusion=dict(Intensity=.9, ThicknessModifier=1.4), **B(1.0, 1.15), **exposure(.3, 2.8, 65, 97), Vignette=dict(Mode="Classic", Intensity=.2, Smoothness=.45))))
def apply(n):
    h, fx = LOOKS[n]; f = f"{L.LAB}/ab/{n}.cfg"; open(f, "w").write(K.text(n, h, **fx)); return L.light("profile", file=f, fixed=1)
def frame(on): L.put("UnityEngine.Time.timeScale", "0" if on else "1")
def sheet(names, out, w=960):
    n = len(names); c = 2 if n <= 4 else 3; W = w if c == 2 else 640; H = W * 9 // 16
    subprocess.run(["ffmpeg", "-y", "-v", "error", *sum((["-i", f] for f in names), []), "-filter_complex", "".join(f"[{i}]scale={W}:{H}[a{i}];" for i in range(n)) + "".join(f"[a{i}]" for i in range(n)) + (f"xstack=inputs={n}:layout=" + "|".join(f"{W*(i%c)}_{H*(i//c)}" for i in range(n)) if n > 1 else "copy"), out], check=True)
def space(v, el=0, pitch=60, dist=70, hdg=60):
    if L.light("state").split("alt ")[1].split()[0] < "150000" or len(L.light("state").split("alt ")[1].split()[0]) < 6: L.light("hold", height=0); L.call("GpuProbe.orbit", body="Kerbin", alt=150000); time.sleep(6)
    L.light("sun", elevation=el, morning=1); time.sleep(3); L.call("GpuProbe.cam", pitch=math.radians(pitch), hdg=math.radians(hdg), dist=dist); time.sleep(4)
def view(v, el, ns, tag=None, **kw):
    o = L.LAB + "/ab"; os.makedirs(o, exist_ok=True); tag = tag or v; (space if v.startswith('space') else S.go)(v, el=el, **kw); frame(1); fs = []
    try:
        for n in ns: apply(n); time.sleep(1.2); f = f"{o}/{tag}_{n}.png"; L.shot(f); fs.append(f)
    finally: frame(0)
    sheet(fs, f"{o}/{tag}.jpg"); return fs
def numbers(fs):
    r = subprocess.run([os.path.expanduser("~/minisystem/.venv/bin/python"), "-c", "import sys,numpy as np\nfrom PIL import Image\nfor f in sys.argv[1:]:\n a=np.asarray(Image.open(f).convert('RGB').resize((960,540)),float); y=a@[.2126,.7152,.0722]; print(f.split('/')[-1][:-4].ljust(26),'p1/10/50/90/99',np.percentile(y,[1,10,50,90,99]).round(),'white %.3f black %.3f'%((a.min(-1)>=250).mean(),(y<=6).mean()))", *fs], capture_output=True, text=True); print(r.stdout, r.stderr[-300:])
if __name__ == "__main__":
  for spec in sys.argv[1].split():
    v, el = spec.split(":")[:2]; kw = dict(x.split("=") for x in spec.split(":")[2:]); numbers(view(v, float(el), sys.argv[2:], tag=v + el, **{k: float(x) for k, x in kw.items()}))

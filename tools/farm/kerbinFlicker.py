#!/usr/bin/env python3
"""Do Kerbin's woods flicker where single trees give way to the canopy? Films consecutive frames in flight (KerbinProbe.film, a 60th of a second apart) and measures how much each pixel jumps:
|this frame - the mean of the one before and the one after|, which smooth motion hardly touches. And the pattern that stands still on the screen while the woods move ("fixed to the screen": a dither shows as a needle in the spectrum of the mean of all frames). Printed by distance from the camera (flat ground assumed), and saved as a picture.
  kerbinFlicker.py OUT KM NORTH_KM [CASE..]     CASE = name:speed:canopy(0, 1):tree range:aa mode:scale, default "now:120:1:3300:10:50" "trees:120:0:6000:10:50"
VIEW = pitch:distance:heading (8:60:270), HEIGHT, FRAMES (48), KEEP=1 uses the flight that is loaded. Needs the probe (kerbinWest.py build)."""
import math, os, subprocess, sys, time
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BANDS = (800, 1400, 2000, 2200, 2475, 2750, 3300, 4500, 7000, 12000)


def measure(f, w, h, n, png, height, pitch, fov=60.):
    from PIL import Image
    a = np.memmap(f, np.uint8, "r", shape=(n, h, w, 3)); jump = np.zeros((h, w), np.float32); prev, here = (a[i].astype(np.float32).mean(-1) for i in (0, 1))
    for i in range(2, n): nxt = a[i].astype(np.float32).mean(-1); jump += np.abs(here - (prev + nxt) / 2); prev, here = here, nxt
    jump = jump[::-1] / (n - 2); Image.fromarray(np.clip(jump * 12, 0, 255).astype(np.uint8)).save(png + "_jump.png"); Image.fromarray(a[n // 2][::-1]).save(png + ".png")
    # a pattern fixed to the screen: the scene smears out over the film, a dither does not and stands in the spectrum as a needle. How often the middle strength of fine detail the strongest needle has: up to some 300 without one
    m = np.mean([a[i].astype(np.float32).mean(-1) for i in range(n)], 0)[::-1]; q = m[h // 3:h // 3 + 256, :512]; f2 = np.abs(np.fft.fft2((q - q.mean()) * np.hanning(256)[:, None] * np.hanning(512)[None])); fine = f2[np.hypot(np.fft.fftfreq(512)[None], np.fft.fftfreq(256)[:, None]) > .12]; needle = float(fine.max() / np.median(fine))
    y = (np.arange(h) + .5 - h / 2) / (h / 2) * math.tan(math.radians(fov / 2)); down = np.degrees(np.arctan(y)) + pitch; away = np.where(down > .5, height / np.sin(np.radians(np.maximum(down, .5))), 1e9); mid = slice(0, w // 3)       # the left third: no craft in it
    return [float(jump[(away >= lo) & (away < hi), mid].mean()) if ((away >= lo) & (away < hi)).any() else float("nan") for lo, hi in zip(BANDS, BANDS[1:])], needle


if __name__ == "__main__":
    if sys.argv[1] == "measure":         # in the project's own Python: the one with kRPC has no Pillow
        f, w, h, n, png, height, pitch = sys.argv[2:]; r, needle = measure(f, int(w), int(h), int(n), png, float(height), float(pitch)); print(" ".join(f"{v:5.2f}" for v in r), f"| fixed to the screen {needle:.0f}"); sys.exit()
    import munTour as mt, kerbinWest as kw
    out, km, north = os.path.abspath(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]); os.makedirs(out, exist_ok=True); p, d, hd = map(float, os.environ.get("VIEW", "8:60:270").split(":")); n = int(os.environ.get("FRAMES", 48))
    c, sc = mt.connect() if os.environ.get("KEEP") else kw.start(); sc.ui_visible = False; print("jump per frame, of 255, by distance:", " ".join(f"{a}-{b}" for a, b in zip(BANDS, BANDS[1:])))
    for case in sys.argv[4:] or ["now:120:1:3300:10:50", "trees:120:0:6000:10:50"]:
        name, speed, canopy, rng, mode, scale = case.split(":"); mt.do("call", "KerbinProbe.aa", f"mode={mode}", f"scale={scale}"); mt.do("call", "KerbinProbe.far", f"canopy={canopy}", f"range={rng}"); kw.hop(km, north=north); mt.cam(sc, hd, p, d); time.sleep(8); kw.hop(km, float(speed), north=north); time.sleep(3)
        f = f"{out}/{name}.raw"; r = mt.do("call", "KerbinProbe.film", f"file={f}", f"frames={n}").split(); print(f"{name:12}", end=" ")
        try: w, h, k = map(int, r[-3:])
        except ValueError: sys.exit(" ".join(r))
        hs = sc.active_vessel.flight(sc.bodies["Kerbin"].reference_frame).surface_altitude; print(f"{hs:.0f} m up", subprocess.run([f"{ROOT}/.venv/bin/python", os.path.abspath(__file__), "measure", f, *map(str, (w, h, k)), f"{out}/{name}", str(hs), str(p)], check=True, capture_output=True, text=True).stdout.strip(), flush=True)
        if not os.environ.get("RAW"): os.remove(f)
    mt.do("call", "KerbinProbe.far", "canopy=1", "range=3300"); kw.hop(km, north=north); c.close()

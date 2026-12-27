#!/usr/bin/env python3
"""The live weather in kscale1 (plugin built with TUNE=1, KerbinProbe installed; farmBoot.sh does the boot).
  weatherTour.py start [EL]            the hovering probe near the space center, Sun EL degrees up in the morning (35)
  weatherTour.py state | set k=v ..    the plugin's numbers; its knobs (cover, softness, mountains, height, on)
  weatherTour.py dump DIR              the maps as pictures
  weatherTour.py at LAT LON HEIGHT     move the probe
  weatherTour.py shot OUT.png PITCH DIST HEADING
  weatherTour.py clip OUT.mp4 FRAMES WARP PITCH DIST HEADING   film at 60 frames a second under time warp WARP (an index, 0 = none; the vessel must be landed or in orbit); PITCH = map: map view, DIST from Kerbin
  weatherTour.py globe OUT.mp4 FRAMES WARP      film of the cloud maps themselves, fixed to the ground
Needs ~/krpcLab/.venv/bin/python"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
if sys.argv[1:2] != ["look"]: import munTour as mt


def state(): return mt.do("call", "Weather.state")


def ready(limit=60):
    t = time.time()
    while time.time() - t < limit:
        s = state()
        if "ready=True" in str(s): return s
        time.sleep(1)
    raise SystemExit("not ready: " + str(s))


def at(la, lo, h): return mt.do("call", "KerbinProbe.hop", f"lat={la}", f"lon={lo}", f"height={h}", "speed=0", "heading=90")


def dump(d):
    import subprocess
    os.makedirs(d, exist_ok=True); said = str(mt.do("call", "Weather.dump", "dir=" + os.path.abspath(d))); print(said); subprocess.run([f"{HERE}/../../.venv/bin/python", os.path.abspath(__file__), "look", d, said], check=True)


def look(d, said):                                          # in the project's own Python, which has numpy and PIL
    import numpy as np
    from PIL import Image
    t = np.array([float(v) for v in said.split("turn=")[1].split()[0].split(",")]).reshape(3, 3); u, v = np.meshgrid((np.arange(256) + .5) / 256 * 2 * np.pi - np.pi, (np.arange(128) + .5) / 128 * np.pi); g = np.stack([np.sin(u) * np.sin(v), np.cos(v), np.cos(u) * np.sin(v)], -1) @ t.T; la, lo = np.degrees(np.arcsin(g[..., 1].clip(-1, 1))), np.degrees(np.arctan2(g[..., 2], g[..., 0]))
    def places(what, f):                                    # strongest 160 km squares by day: Sun 5 to 60 degrees up in the morning at the space center's side
        f = f.reshape(128, f.shape[0] // 128, 256, f.shape[1] // 256).mean((1, 3)) * (np.abs((lo + 74.6 + 180) % 360 - 180) < 25) * (np.abs(la) < 75); i = np.argsort(f.ravel())[::-1][:3]; print(f"  {what}:", ", ".join(f"{f.ravel()[k]:.2f} at {la.ravel()[k]:.1f} {lo.ravel()[k]:.1f}" for k in i))
    for w in said.split():
        n, _, s = w.partition("=")
        if n not in ("low", "towers", "rain", "mist"): continue
        x, y = map(int, s.split("x")); a = np.fromfile(f"{d}/{n}.raw", np.uint8).reshape(y, x, 4); print(n, "cover mean", (a[..., 0] / 255).mean().round(3), "over .45:", (a[..., 0] > 115).mean().round(3), "kind where covered", np.percentile(a[..., 1][a[..., 0] > 100] / 255, [10, 50, 90, 99]).round(2) if (a[..., 0] > 100).any() else "")
        Image.fromarray(np.dstack([a[..., 0], a[..., 1], a[..., 2]])).resize((2048, 1024), Image.BOX).save(f"{d}/{n}.png")
        c, k = a[..., 0] / 255., a[..., 1] / 255.
        if n == "mist": places("mist", c)
        if n == "rain": places("rain", c * (k < .4)); places("thunder", c * (k > .4) * (k < .75)); places("snow", a[..., 2] / 255.)
        if n == "low": Image.fromarray(a[y * 3 // 8:y * 3 // 8 + 1024, x // 4:x // 4 + 1536, 0]).save(f"{d}/lowClose.png")


def clip(out, frames, warp, pitch, dist, heading):
    import subprocess, tempfile
    k, sc = mt.connect(); sc.ui_visible = False; m = sc.camera
    if pitch == "map": m.mode = type(m.mode).map; time.sleep(1); m.focussed_body = sc.bodies["Kerbin"]; m.heading, m.pitch, m.distance = float(heading), 15, float(dist)
    else: mt.cam(sc, float(heading), float(pitch), float(dist))
    time.sleep(2); sc.rails_warp_factor = int(warp); time.sleep(3); a = state()
    with tempfile.NamedTemporaryFile(dir=os.path.dirname(os.path.abspath(out)), suffix=".rgb") as f:
        said = str(mt.do("call", "KerbinProbe.film", "file=" + f.name, "frames=" + frames)).split(); b = state(); sc.rails_warp_factor = 0; w, h = said[1:3]
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", "60", "-i", f.name, "-vf", "vflip,format=yuv420p", "-c:v", "libx264", "-crf", "18", out], check=True)
    ut = lambda s: float(s.split(" ut=")[1].split()[0]); print(f"{out}: {int(frames)} frames, about {ut(b) - ut(a):.0f} s of game time; {b.strip()}")


def globe(out, frames, warp):                              # in map view, where the cloud frame stands still over the ground
    import subprocess
    k, sc = mt.connect(); m = sc.camera; m.mode = type(m.mode).map; time.sleep(1); m.focussed_body = sc.bodies["Kerbin"]; m.distance = 5.5e6; sc.rails_warp_factor = int(warp); time.sleep(3); a = state(); raw = os.path.abspath(out) + ".raw"; mt.do("call", "Weather.film", "file=" + raw, "frames=" + frames); b = state(); sc.rails_warp_factor = 0
    subprocess.run([f"{HERE}/../../.venv/bin/python", os.path.abspath(__file__), "look", "globe", raw, out], check=True); os.remove(raw); ut = lambda s: float(s.split(" ut=")[1].split()[0]); print(f"{out}: about {ut(b) - ut(a):.0f} s of game time")


def globeVideo(raw, out):
    import subprocess
    import numpy as np
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None; H = f"{HERE}/../../data/kerbin/height16k.r16"; z = np.memmap(H, "<u2", "r").reshape(8192, 16384)[4::8, 4::8] * .17 - 5000; land = np.where(z[..., None] > 0, np.array([92, 104, 70]) + (z[..., None].clip(0, 4000) / 4000 * 70), np.array([24, 48, 92])); back = (((.5 + (90 - ((np.arange(2048) + .5) / 2048 * 360 - 180)) / 360) % 1) * 2048).astype(int)       # the cloud frame runs against longitude
    f = np.memmap(raw, np.uint8, "r").reshape(-1, 2, 1024, 2048, 4); v = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "2048x1024", "-r", "30", "-i", "-", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "20", out], stdin=subprocess.PIPE)
    for x in f:
        o = land.astype(np.float32)
        for m in x[:, :, back]: a = m[..., 3:4] / np.float32(255); o = o * (1 - a) + m[..., :3] * np.float32(1)
        v.stdin.write(o.clip(0, 255).astype(np.uint8).tobytes())
    v.stdin.close(); v.wait()


if __name__ == "__main__":
    c = sys.argv[1]; a = sys.argv[2:]
    if c == "start":
        import kerbinWest as kw; mt.do("call", "KerbinProbe.hop", "height=0") if "FLIGHT" in str(mt.do("status")) else None; k, sc = kw.start(float(a[0]) if a else 35.); sc.ui_visible = False; print(ready())
    elif c == "state": print(state())
    elif c == "set": print(mt.do("call", "Weather.set", *a))
    elif c == "dump": dump(a[0])
    elif c == "look": globeVideo(*a[1:]) if a[0] == "globe" else look(*a)
    elif c == "globe": globe(*a)
    elif c == "clip": clip(*a)
    elif c == "at": print(at(*map(float, a)))
    elif c == "shot":
        k, sc = mt.connect(); sc.ui_visible = False; mt.cam(sc, float(a[3]), float(a[1]), float(a[2])); time.sleep(2); mt.do("screenshot", os.path.abspath(a[0]))

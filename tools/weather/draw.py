#!/usr/bin/env python3
"""Pictures and videos from the output of logs/weather/weather.

  draw.py sheet RUN.bin W OUT.png [frame ..]      clouds, rain, warmth and wind of a few frames
  draw.py film RUN.bin W OUT.mp4 [label [fps [SKIP]]]   flat map: clouds white, rain blue, mist cream, dust brown, lightning; night side dark
  draw.py mean RUN.bin.mean W                     rain against climate.py, by latitude and place"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLANES = 15
font = lambda s: ImageFont.truetype(subprocess.run(["fc-match", "-f", "%{file}", "sans"], capture_output=True, text=True).stdout, s)


def ground(w):
    """The planet seen from above, plain: our land's heights and woods."""
    c = np.load(f"{ROOT}/logs/procKerbin/climate.npz"); k = c["sea"].shape[1]
    sea, z, wood, rain = c["sea"], c["z"], c["woods"], c["rain"]; la = np.abs(90 - (np.arange(k // 2) + .5) / k * 360)[:, None]
    dry = np.clip(1 - rain / 500, 0, 1); land = np.stack([.33 + .4 * dry - .16 * wood, .42 + .22 * dry - .1 * wood, .2 + .22 * dry - .08 * wood], -1)
    snow = np.clip((la - 70) / 6, 0, 1) + np.clip((z - 2600) / 900, 0, 1); land = land + (np.array([.88, .91, .95]) - land) * np.clip(snow, 0, 1)[..., None]
    gx = np.roll(z, -1, 1) - np.roll(z, 1, 1); gy = np.gradient(z)[0]; land *= np.clip(1 + (-gx - gy) / 1800, .55, 1.4)[..., None]
    rgb = np.where(sea[..., None], np.array([.05, .13, .25]), land)
    return np.asarray(Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).resize((w, w // 2), Image.LANCZOS), np.float32) / 255


def frames(path, w):
    return np.memmap(path, np.uint8, "r").reshape(-1, PLANES, w // 2, w)


def big(a, w):
    return np.asarray(Image.fromarray(a).resize((w, w // 2), Image.BICUBIC), np.float32) / 255


def night(t, w):                                         # sunlight along a row, 0..1, t seconds after noon at longitude 0
    a = 2 * np.pi * ((np.arange(w) + .5) / w - .5 + t / 32324.138); return np.clip(np.cos(a) * 3 + .5, 0, 1)


def look(f, g, t=None):
    w = g.shape[1]; low, tall, high, rain = (big(f[k], w) for k in range(4)); img = g.copy()
    for a, c in ((low * .85, (.86, .88, .91)), (tall, (1, 1, 1)), (high * .5, (.93, .96, 1))):
        img += (np.array(c, np.float32) - img) * a[..., None]
    mist, dust = big(f[7], w), big(f[8], w)
    for a, c in ((dust * .8, (.8, .62, .38)), (np.clip(mist * 1.3, 0, .9), (.98, .86, .62))):
        img += (np.array(c, np.float32) - img) * a[..., None]
    wet = np.clip((rain * 5 - .25) / 1.5, 0, 1) * .75
    img = img + (np.array([.13, .38, .85], np.float32) - img) * wet[..., None]
    if t is None:
        return img
    img *= (.38 + .62 * night(t, w))[None, :, None]; dark = 1 - night(t, w)[None, :]
    return img + np.array([1., .95, 1.], np.float32) * (np.clip(big(f[9], w) * 3, 0, 1) * (np.random.default_rng(int(t)).random((w // 2, w)) > .985) * (.4 + .6 * dark))[..., None]


def sheet(run, w, out, *at):
    F, W, rows = frames(run, w), 1024, []; g = ground(W)
    for k in map(int, at or np.linspace(len(F) * .5, len(F) - 1, 3)):
        f = F[k]; a = (look(f, g) * 255).clip(0, 255).astype(np.uint8); t = big(f[4], W) * 2 - 1
        b = np.stack([.5 + t * .5, .5 - np.abs(t) * .35, .5 - t * .5], -1); b = Image.fromarray((b * 255).astype(np.uint8)); d = ImageDraw.Draw(b)
        u, v = f[5].astype(float) / 255 * 80 - 40, f[6].astype(float) / 255 * 80 - 40; s = w // 64; q = W / w
        for j in range(s // 2, w // 2, s):
            for i in range(s // 2, w, s):
                x, y = i * q, j * q; d.line((x, y, x + u[j, i] * 1.1, y - v[j, i] * 1.1), fill=(20, 20, 20), width=1); d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(20, 20, 20))
        rows.append(np.concatenate([a, np.asarray(b)], 1))
    Image.fromarray(np.concatenate(rows)).save(out)


def film(run, w, out, label="", fps=24, start=0):
    F, W = frames(run, w), 1440; g = ground(W); p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{W // 2}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE); ft = font(22)
    for k in range(len(F)):
        i = Image.fromarray((look(F[k], g, start * 86400 + k * 3600 + 900) * 255).clip(0, 255).astype(np.uint8)); ImageDraw.Draw(i).text((16, 12), label.replace("%d", f"{k / 24:.1f}"), fill=(255, 255, 255), font=ft, stroke_width=2, stroke_fill=(0, 0, 0)); p.stdin.write(i.tobytes())
    p.stdin.close(); sys.exit(p.wait())


def mean(path, w):
    m = np.fromfile(path, np.float32).reshape(4, w // 2, w); c = np.load(f"{ROOT}/logs/procKerbin/climate.npz"); k = 1024 // w; av = lambda a: a.astype(float).reshape(w // 2, k, w, k).mean((1, 3))
    got, want, sea = m[0] * 24 * 365, av(c["simulated"]), av(c["sea"]) > .5; la = 90 - (np.arange(w // 2) + .5) / w * 360; g = np.cos(np.radians(la))[:, None] * np.ones(w)
    A = lambda a, s: float((a * g)[s].sum() / g[s].sum()); r = lambda a: np.argsort(np.argsort(a)).astype(float); L = ~sea
    print(f"rain mm/yr, here (climate.py): all {A(got, L | sea):.0f} ({A(want, L | sea):.0f})  land {A(got, L):.0f} ({A(want, L):.0f})  low cloud {A(m[1], L | sea):.2f}  rank agreement on land {np.corrcoef(r(got[L]), r(want[L]))[0, 1]:.2f}")
    print("  land by latitude: " + "  ".join(f"{a} {A(got, L & (abs(la)[:, None] >= a) & (abs(la)[:, None] < a + 10)):.0f} ({A(want, L & (abs(la)[:, None] >= a) & (abs(la)[:, None] < a + 10)):.0f})" for a in range(0, 90, 10)))
    for n, k in (("high", 2), ("low", 3)):
        print(f"  {n} wind to the east by latitude: " + "  ".join(f"{a} {m[k][np.argmin(abs(la - a))].mean():.0f}" for a in range(-80, 81, 10)))


if __name__ == "__main__":
    a = sys.argv
    dict(sheet=lambda: sheet(a[2], int(a[3]), a[4], *a[5:]), film=lambda: film(a[2], int(a[3]), a[4], *a[5:6], *map(int, a[6:8])), mean=lambda: mean(a[2], int(a[3])))[a[1]]()

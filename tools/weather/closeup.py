#!/usr/bin/env python3
"""What the visible clouds would look like: today's painted cloud map, the same map ruled by the simulated weather, and with mountains. 576 m a pixel, from above, no shading by the game.

  closeup.py RUN.bin W FRAME OUT.png [lat lon]      without a place: the mountains with the most wind and half a sky"""
import sys

import numpy as np
from PIL import Image, ImageDraw
import cupy as cp
import cupyx.scipy.ndimage as gpu

import draw

class nd:                                                # scipy's filters are not installed: the GPU's, for plain arrays
    gaussian_filter = staticmethod(lambda a, s, **k: cp.asnumpy(gpu.gaussian_filter(cp.asarray(a), s, **k)))
    map_coordinates = staticmethod(lambda a, at, **k: cp.asnumpy(gpu.map_coordinates(cp.asarray(a), cp.stack([cp.asarray(q, cp.float32) for q in at]), **k)))
    shift = staticmethod(lambda a, d, **k: cp.asnumpy(gpu.shift(cp.asarray(a), d, **k)))


SIZE, FULL, REACH = 900, 16384, 14                       # pixels a side; the maps' width; steps of 1.5 km that a mountain's cloud trails downwind
run, w, frame, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
F = draw.frames(run, w)[frame].astype(np.float32); low, tall, wind = F[0] / 255, F[1] / 255, F[5:7] / 255 * 80 - 40
Z = np.memmap(f"{draw.ROOT}/data/kerbin/height16k.r16", "<u2", "r").reshape(8192, FULL)
k = FULL // w; zs = Z[::4, ::4].astype(np.float32).reshape(2048 // (k // 4), k // 4, w, k // 4).mean((1, 3)) * .17 - 5000
if len(sys.argv) > 6:
    j, i = int((90 - float(sys.argv[5])) / 180 * 8192), int((float(sys.argv[6]) + 180) / 360 * FULL)
else:
    la = np.abs(90 - (np.arange(w // 2) + .5) / w * 360)[:, None]; b = lambda a: nd.gaussian_filter(a, 6, mode="wrap")
    s = b(np.maximum(zs, 0)) / 1000 * np.clip(np.hypot(*map(b, wind)), 0, 12) * (1 - 2 * np.abs(b(low) - .5)) * (la < 55); s[:, :30] = s[:, -30:] = 0; j, i = np.array(np.unravel_index(np.argmax(s), s.shape)) * k
j0, i0 = max(0, j - SIZE // 2) // 4 * 4, max(0, min(FULL - SIZE, i - SIZE // 2)) // 4 * 4


def bc4(path):                                           # the window's blocks of a one-channel map
    m = np.memmap(path, np.uint8, "r", offset=128, shape=(2048, FULL // 4, 8))[j0 // 4:(j0 + SIZE) // 4, i0 // 4:(i0 + SIZE) // 4].astype(np.uint64)
    a, c = m[..., 0].astype(float), m[..., 1].astype(float); bits = sum(m[..., 2 + n] << np.uint64(8 * n) for n in range(6)); t = np.where((a > c)[..., None], np.stack([a, c] + [((7 - n) * a + n * c) / 7 for n in range(1, 7)], -1), np.stack([a, c] + [((5 - n) * a + n * c) / 5 for n in range(1, 5)] + [a * 0, a * 0 + 255], -1))
    q = np.stack([(bits >> np.uint64(3 * n)) & np.uint64(7) for n in range(16)], -1).astype(int); v = np.take_along_axis(t, q, -1).reshape(*a.shape, 4, 4)
    return v.transpose(0, 2, 1, 3).reshape(SIZE, SIZE) / 255


paint = bc4(f"{draw.ROOT}/GameData/MiniSystem/PluginData/Clouds/KerbinBaseCoverage.dds"); z = np.maximum(Z[j0:j0 + SIZE, i0:i0 + SIZE].astype(np.float32) * .17 - 5000, 0)
yy, xx = np.mgrid[0:SIZE, 0:SIZE]; at = [(yy + j0 + .5) / k - .5, (xx + i0 + .5) / k - .5]; up = lambda a: nd.map_coordinates(a, at, order=1, mode="nearest")
C, T, U, V = up(nd.gaussian_filter(low, 1)), up(tall), up(nd.gaussian_filter(wind[0], 3)), up(nd.gaussian_filter(wind[1], 3)); step = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
soft = nd.gaussian_filter(z, 3); gy, gx = np.gradient(soft, 576.); climb = U * gx - V * gy; sp = np.hypot(U, V) + 1        # rows run south
trail = sum(nd.map_coordinates(climb, [yy + n * 2.6 * V / sp, xx - n * 2.6 * U / sp], order=1, mode="nearest") * np.exp(-n / 5) for n in range(REACH)) / 5
rank = np.searchsorted(np.sort(paint.ravel()[::7]), paint.ravel()).reshape(paint.shape) / (paint.size / 7); fill = lambda c: step(rank, 1.02 - c - .13, 1.02 - c + .17) * step(c, .02, .15)
now, weather = step(paint, .12, .5), fill(C); hills = fill(np.clip(C + np.clip(trail * 2.2, -.5, .6), 0, 1))
sea = z <= 0; h = np.clip(z / 3500, 0, 1)[..., None]; ground = np.array([.2, .31, .13]) * (1 - h) + np.array([.5, .46, .4]) * h; dy, dx = np.gradient(z, 576.); ground = ground * np.clip(1 + (-dx * .7 - dy * .7) * 2.2, .35, 1.7)[..., None]; ground = np.where(sea[..., None], np.array([.05, .13, .25]), ground)


def see(c):
    s = nd.shift(c, (4, 4), order=1, mode="nearest"); g = ground * (1 - .45 * s[..., None]); d = np.gradient(nd.gaussian_filter(c, 1.2)); light = np.clip(.88 + (d[1] + d[0]) * 1.1, .6, 1.05)
    return g + (light[..., None] * np.array([.97, .98, 1.]) - g) * (c * .93)[..., None]


img = Image.fromarray((np.clip(np.concatenate([see(now), see(weather), see(hills)], 1), 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(img); ft = draw.font(26)
for n, t in enumerate(("today: the painted map", "ruled by the weather", "and by the mountains")):
    d.text((n * SIZE + 18, 14), t, fill="white", font=ft, stroke_width=2, stroke_fill="black")
u, v = float(U.mean()), float(V.mean()); q = 90 / max(np.hypot(u, v), 1); x, y = 2 * SIZE + 90, SIZE - 90; e = (x + u * q * .5, y - v * q * .5); d.line((x - u * q * .5, y + v * q * .5, *e), fill="white", width=4); d.ellipse((e[0] - 7, e[1] - 7, e[0] + 7, e[1] + 7), fill="white"); d.text((x - 60, y + 50), f"wind {np.hypot(u, v):.0f} m/s", fill="white", font=draw.font(18))
img.save(out); print(f"lat {90 - (j0 + SIZE / 2) / 8192 * 180:.1f} lon {(i0 + SIZE / 2) / FULL * 360 - 180:.1f}, highest {z.max():.0f} m, sky covered {now.mean():.2f} {weather.mean():.2f} {hills.mean():.2f}")

"""Kinds of shore, and where on Kerbin each one stands. Used by region.py (K = that module), which builds a square round any of these places.

A kind takes d, the distance in km inland from stock's smoothed shore (sea negative), and returns the new d and, where it needs them:
  low     0..1  no hills at the shore: beaches and marsh, not cliffs        cliff  height in m of the wall at the water
  shoal   0..1  water only a few metres deep (lagoons, reefs)               deep   0..1  the bottom falls away at once (fjords)
  high    0..1  mountains right to the water
Stock's shape decides the place: each kind stands where stock's coast already hints at it. Reasons and the user's words: notes/kerbin.md."""
import cupy as cp
import numpy as np

#          lat      lon     kind         picture's middle (km east, north) and half width; then the slanted view: km east, km north, km out to sea from the nearest shore (None: exactly there), metres up,
#                                       heading (0 after a shore distance: along the shore, land on the left), pitch, sun heading, sun height
SITES = {
    "fjords":   (62., 41., "fjords", (-20, 10, 85), (1.5, -22, 1., 700, 70, -8, 200, 40), "Fjords, 62° north"),
    "barrier":  (51., 108., "barrier", (0, 20, 95), (-30, 54, None, 1300, 88, -13, 200, 40), "Strip islands and lagoons, 51° north"),
    "delta":    (20., -39., "delta", (-20, 45, 85), (13, 20, None, 3600, 322, -19, 240, 42), "River delta, 20° north"),
    "straight": (4., 17.5, "straight", (0, 40, 95), (-12, 28, .5, 420, 0, -9, 280, 36), "Straight beach, 4° north"),
    "cliffs":   (36., 89., "cliffs", (-20, 10, 85), (-38, -56, 1.1, 230, 0, -4, 110, 36), "White cliffs, 36° north"),
    "skerries": (61., -68., "skerries", (30, 10, 85), (20, 34, None, 3000, 18, -14, 210, 36), "A thousand islands, 61° north"),
    "atolls":   (15., 119.7, "atolls", (0, 0, 85), (-19, -19, None, 2600, 45, -17, 230, 48), "Ring islands round an old volcano, 15° north"),
    "drowned":  (-36.6, 110., "drowned", (0, 0, 95), (-18, 40, None, 3200, 285, -17, 220, 38), "Drowned river valleys, 37° south"),
}


def step(a, b, x):
    t = cp.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def straight(K, d, x, y):
    d = K.soft(d, 20e3 / K.DX)
    return dict(d=d + .5 * K.noise(60, 301) + .12 * K.noise(9, 302), low=1.)


def barrier(K, d, x, y):
    b = K.soft(d, 8e3 / K.DX) + .8 * K.noise(35, 311)
    b = b - 13 * step(.25, .75, K.noise(34, 312)) * (1 - step(6, 22, b))                       # bays behind the islands
    b = b - 9 * cp.exp(-(K.noise(30, 313, octaves=2) / .065) ** 2) * (1 - step(3, 11, b))      # and the river mouths that feed them
    o = K.soft(d, 14e3 / K.DX)                                                                 # the strip follows the wide shape of the coast, not its bays
    off = -o - (7.5 + 2.5 * K.noise(70, 314))
    strip = (.95 + .55 * K.noise(16, 315)) - cp.abs(off) - 3.5 * step(.38, .60, K.noise(26, 316)) # a few gaps where the tide runs through
    marsh = 2.4 * (K.noise(5, 317, octaves=3) - .50 - .5 * step(-1, -5, b))
    lagoon = step(-.5, .5, -off) * step(1.0, 0, b)
    return dict(d=cp.maximum(b, cp.maximum(strip, cp.where((b < 0) & (off < -1.2), marsh, -9))), low=1., shoal=lagoon)


def skerries(K, d, x, y):
    b = d + 3.6 * K.noise(19, 321) + 2.2 * K.noise(8, 322, octaves=2)
    env = 1 - step(3, 34, -d)
    isl = 5 * (K.noise(7.5, 323, octaves=4, gain=.62) + .35 * K.noise(30, 324) + .06 - 3 * (1 - env))
    return dict(d=cp.maximum(b, isl), low=.35)


def cliffs(K, d, x, y):
    b = K.soft(d, 6e3 / K.DX) + 2.2 * K.noise(26, 331) + 1.2 * K.noise(9, 332) + .5 * K.noise(3.2, 333)
    wall = cp.clip(170 + 150 * K.noise(24, 334) + 40 * K.noise(6, 335), 0, 420) * step(-.75, -.45, K.noise(20, 336))      # with a beach in the gaps
    return dict(d=b, low=0., cliff=wall, deep=.12)


def atolls(K, d, x, y):
    wx, wy = x + 2.2 * K.noise(14, 341) + .7 * K.noise(4, 342), y + 2.2 * K.noise(14, 343) + .7 * K.noise(4, 344)
    out, shoal = cp.full(x.shape, -200., cp.float32), cp.zeros(x.shape, cp.float32)
    for a, b, R, hole in ((0, 0, 9.5, 0), (0, 0, 17, 1), (-31, 26, 11, 1), (-55, 47, 7, 1), (-47, 14, 5, 1), (29, -21, 13, 1), (52, -40, 8, 1), (61, -17, 5, 1), (38, 33, 6, 1), (-14, -46, 7, 1), (74, -58, 5, 1)):
        r = cp.hypot(wx - a, (wy - b) * 1.12)
        if hole:
            gate = K.noise(11, 345 + int(R)) + .5 * K.noise(4, 346)                            # land on part of the ring only, the rest is reef just under water
            out = cp.maximum(out, cp.maximum(-cp.abs(r - R) - .02, (.80 * cp.clip(gate + .55, -1, 1) - cp.abs(r - R))))
            shoal = cp.maximum(shoal, step(R + 1.6, R + .4, r))
        else:
            out = cp.maximum(out, (R - r) * .8)
    return dict(d=cp.maximum(out, -200), low=cp.where(cp.hypot(x, y) < 12, .5, 1.), shoal=shoal, high=step(12, 8, cp.hypot(x, y)), deep=.5)


def flood(K, d, area, h, dx, least, reach, top, half, head):
    """The sea fills the river valleys: of rivers that drain over `least` km2, up to `reach` km inland, below `top` m. Half width in km at the mouth and at the head."""
    n = area.shape[0]
    far = K.zoom(cp.maximum(d, 0), n / K.N, order=1, grid_mode=True, mode="nearest")
    run = (area > least * 1e6) & (far < reach) & (h < top) & (far > 0)
    e, i = K.distance_transform_edt(~run, return_indices=True)
    w = head + (half - head) * (1 - step(0, 1, far[i[0], i[1]] / reach))
    gap = K.soft(e.astype(cp.float32) * dx / 1e3 - w, 1.)
    gap = K.zoom(gap, K.N / n, order=1, grid_mode=True, mode="nearest")
    j = cp.arange(K.N, dtype=cp.float32)
    a, b = cp.meshgrid(j, j, indexing="ij")
    gap = K.map_coordinates(gap, cp.stack([a + 1.6 * K.noise(9, 351), b + 1.6 * K.noise(9, 352)]), order=1, mode="nearest") + .35 * K.noise(4, 353)
    return cp.where(d > -1, cp.minimum(d, gap), d)


def fjords(K, d, x, y):
    b = d + 2.0 * K.noise(17, 361) + 1.2 * K.noise(6, 362)
    area, h, dx = K.rivers(b, .55, 1.0)
    b = flood(K, b, area, h, dx, 150, 70, 650, 1.9, 1.0)
    isl = 4 * (K.noise(8, 363, octaves=3) - .30 - 3 * step(5, 22, -d))
    return dict(d=cp.maximum(b, cp.where(d < -.5, isl, -9)), low=0., high=step(95, 50, cp.abs(d)), deep=1.)


def drowned(K, d, x, y):
    b = d + 3.0 * K.noise(24, 371) + 1.6 * K.noise(9, 372)
    area, h, dx = K.rivers(b, .20, .5)
    return dict(d=flood(K, b, area, h, dx, 70, 34, 160, 2.8, .5), low=.55, deep=.1)


def delta(K, d, x, y):
    ax, ay, R = -30., 92., 58.                                                                 # the fan's top, and its radius, km
    r, t = cp.hypot(x - ax, y - ay), cp.arctan2(x - ax, ay - y) - .52                          # angle from south-southeast, where the water is
    b = d + 1.5 * K.noise(24, 381) + .8 * K.noise(8, 382)
    edge = R * (1 + .10 * cp.cos(5.5 * t + .6) + .05 * K.noise(9, 383)) - r
    b = cp.maximum(b, cp.minimum(edge, 30 * (step(1.02, .80, cp.abs(t)) - .5)))
    for i, (a0, w) in enumerate(((-.62, .55), (-.30, .8), (.02, 1.15), (.33, .65), (.66, .8))):  # the arms, each on its own low bank that runs out into the sea
        side = (t - a0 * step(-2, 40, r)) * cp.maximum(r, 1) + (2.0 * K.noise(13, 384 + i) + .8 * K.noise(5, 394 + i)) * step(3, 14, r)
        bank = cp.minimum(2.1 - cp.abs(side), R * 1.17 - r + 3 * K.noise(9, 390))
        b = cp.where(cp.abs(t) < 1.2, cp.maximum(b, bank), b)
        b = cp.where((cp.abs(t) < 1.2) & (r < R * 1.3), cp.minimum(b, cp.abs(side) - w), b)
    up = x - ax + 7 * cp.sin((y - ay) / 17) * step(0, 25, y - ay) + 2 * K.noise(11, 397) * step(0, 10, y - ay)
    b = cp.where((y > ay - 2) & (y < ay + 95), cp.minimum(b, cp.abs(up) - 1.2), b)               # and the river that feeds them
    lakes = 2.6 * (.52 - K.noise(6, 398, octaves=2))
    b = cp.where((edge > 1.5) & (r > 26) & (cp.abs(t) < .85), cp.minimum(b, lakes), b)          # ponds between the arms
    return dict(d=b, low=1., shoal=step(14, 2, -edge) * step(1.3, 1.0, cp.abs(t)))


KINDS = dict(straight=straight, barrier=barrier, skerries=skerries, cliffs=cliffs, atolls=atolls, fjords=fjords, drowned=drowned, delta=delta)

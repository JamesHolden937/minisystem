"""Kinds of shore, as shapes. Where each one stands is not decided here: planet.py works it out, region.py looks it up and blends neighbours. K = the module region.

A kind takes d, the distance in km inland from stock's smoothed shore (sea negative), and returns the new d and, where it needs them:
  low     0..1  no hills at the shore: beaches and marsh, not cliffs        cliff  height in m of the wall at the water
  shoal   0..1  water only a few metres deep (lagoons, reefs)               deep   0..1  the bottom falls away at once (fjords)
  high    0..1  mountains right to the water
K.HILL is the rank (0..1, among all coasts) of the land's height behind the nearest shore; K.MOUTHS the great rivers near by. Reasons and the user's words: notes/kerbin.md."""
import cupy as cp
import numpy as np

# how to look at each sample (the places themselves: planet.py, where a kind stands purest): half width of the picture from above, km; slanted view: metres up, km out to sea, pitch, field, title
SITES = {
    "fjords": (90, 750, 1.0, -8, "Fjords"),
    "skerries": (85, 2600, 3.0, -13, "A thousand low islands"),
    "delta": (60, 4200, 9.0, -20, "River delta"),
    "cliffs": (85, 230, 1.1, -3, "Cliffs"),
    "coves": (85, 700, 1.8, -8, "Coves and headlands"),
    "drowned": (95, 3000, 2.0, -16, "Drowned river valleys"),
    "barrier": (95, 1500, 9.5, -12, "Strip islands and lagoons"),
    "straight": (95, 420, .6, -8, "Long straight beach"),
    "gentle": (85, 600, 1.0, -9, "Quiet gentle shore"),
    "ice": (85, 300, 1.2, -4, "Ice front"),
}


# places chosen to look at rivers, not coasts: latitude, longitude; then as above
RIVERS = {
    "northwest": ((41.5, -151.5), (110, 3200, 0, -17, "Stock's great river, northwest")),
    "jungle": ((1.5, 66.2), (110, 3200, 0, -17, "Jungle river")),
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
    strip = (.95 + .55 * K.noise(16, 315)) - cp.abs(off) - 3.5 * step(.075, .03, cp.abs(K.noise(30, 316)))      # inlets a kilometre or two wide where the tide runs through
    marsh = 2.4 * (K.noise(5, 317, octaves=3) - .50 - .5 * step(-1, -5, b))
    lagoon = step(-.5, .5, -off) * step(1.0, 0, b)
    return dict(d=cp.maximum(b, cp.maximum(strip, cp.where((b < 0) & (off < -1.2), marsh, -9))), low=1., shoal=lagoon)


def skerries(K, d, x, y):
    b = d + 3.6 * K.noise(19, 321) + 2.2 * K.noise(8, 322, octaves=2)
    env = 1 - step(3, 34, -d)
    isl = 5 * (K.noise(7.5, 323, octaves=4, gain=.62) + .35 * K.noise(30, 324) + .06 - 3 * (1 - env))
    return dict(d=cp.maximum(b, isl), low=.35)


def cliffs(K, d, x, y):
    """The higher the land behind, the higher the wall, from 40 m to 400, and the rarer the beaches between."""
    k = step(.62, .98, K.HILL)
    b = K.soft(d, 6e3 / K.DX) + 2.2 * K.noise(26, 331) + 1.2 * K.noise(9, 332) + .5 * K.noise(3.2, 333)
    wall = cp.clip(55 + 165 * k + (30 + 130 * k) * K.noise(24, 334) + (14 + 30 * k) * K.noise(6, 335), 0, 420)
    gap = -.15 - .6 * k
    return dict(d=b, low=.55 * (1 - k), cliff=wall * step(gap - .15, gap + .15, K.noise(20, 336)), deep=.12)


def coves(K, d, x, y):
    """Bays with beaches between headlands with low cliffs."""
    b = K.soft(d, 3e3 / K.DX) + 5.0 * K.noise(19, 3) + 2.6 * K.noise(8.5, 4) + 1.0 * K.noise(4, 5) + .4 * K.noise(2, 6)
    out = K.soft((b > 0).astype(cp.float32), 3.5e3 / K.DX)                                     # under .5 at the water's edge: a headland
    head = step(.50, .40, out)
    return dict(d=b, low=.25 + .6 * step(.48, .62, out), cliff=head * (80 + 60 * K.HILL + 45 * K.noise(12, 337)))


def gentle(K, d, x, y):
    return dict(d=K.soft(d, 4e3 / K.DX) + 1.6 * K.noise(30, 338) + .7 * K.noise(10, 339), low=1.)


def ice(K, d, x, y):
    """The shelf breaks off in a wall of some 40 m, in flat bays."""
    b = K.soft(d, 5e3 / K.DX) + 1.5 * K.noise(22, 341) + .5 * cp.abs(K.noise(5, 342))
    return dict(d=b, low=0., cliff=38 + 10 * K.noise(15, 343), deep=.4)


def flood(K, d, area, h, dx, least, reach, top, half, head):
    """The sea fills the river valleys: of rivers that drain over `least` km2, below `top` m. A large river's bay is long and wide, a small one's short and narrow; none is cut into the polar ice: `reach` km inland and `half` width in km at the mouth
    are those of a river ten times `least`; `head` is the half width at the inner end."""
    n = area.shape[0]
    far = K.zoom(cp.maximum(d, 0), n / K.N, order=1, grid_mode=True, mode="nearest")
    big = cp.clip((area / (least * 1e7)), .1, 4)
    run = (cp.abs(K.spots(n)[3]) < np.radians(71)) & (area > least * 1e6) & (far < reach * big ** .42) & (h < top) & (far > 0)
    if not bool(run.any()):
        return d
    e, i = K.distance_transform_edt(~run, return_indices=True)
    b = big[i[0], i[1]]
    w = head * b ** .2 + (half * b ** .45 - head * b ** .2) * (1 - step(0, 1, far[i[0], i[1]] / (reach * b ** .42)))
    gap = K.soft(e.astype(cp.float32) * dx / 1e3 - w, 1.)
    gap = K.zoom(gap, K.N / n, order=1, grid_mode=True, mode="nearest")
    j = cp.arange(K.N, dtype=cp.float32)
    a, b = cp.meshgrid(j, j, indexing="ij")
    gap = K.map_coordinates(gap, cp.stack([a + 1.6 * K.noise(9, 351), b + 1.6 * K.noise(9, 352)]), order=1, mode="nearest") + .35 * K.noise(4, 353)
    return K.soft(cp.where(d > -1, cp.minimum(d, gap), d), .75e3 / K.DX)                       # no sharp corners at the mouths


def fjords(K, d, x, y):
    b = d + 2.0 * K.noise(17, 361) + 1.2 * K.noise(6, 362)
    area, h, dx = K.rivers(b, .55, 1.0)
    b = flood(K, b, area, h, dx, 55, 44, 650, 2.4, 1.4)
    isl = 4 * (K.noise(8, 363, octaves=3) - .30 - 3 * step(5, 22, -d))
    return dict(d=cp.maximum(b, cp.where(d < -.5, isl, -9)), low=0., high=step(95, 50, cp.abs(d)), deep=1.)


def drowned(K, d, x, y):
    b = d + 3.0 * K.noise(24, 371) + 1.6 * K.noise(9, 372)
    area, h, dx = K.rivers(b, .20, .5)
    return dict(d=flood(K, b, area, h, dx, 45, 24, 170, 2.9, .8), low=.55, deep=.1)


def delta(K, d, x, y):
    """At every great river's mouth a fan of land, as large as the river's water allows, the river (streams() in region.py draws it) splitting into arms on low banks that run out into the sea."""
    b = K.soft(d, 5e3 / K.DX) + 1.5 * K.noise(24, 381) + .8 * K.noise(8, 382)
    lagoon = cp.zeros(d.shape, cp.float32)
    gy, gx = cp.gradient(K.soft(d, 14e3 / K.DX))
    for m, (size, px, py) in enumerate(K.MOUTHS):
        R, W, s = 28 * np.sqrt(size / 1e5), .45 + .75 * np.sqrt(size / 3e5), 500 + 40 * m
        j, i = int(np.clip((py[0] - K.CY) / (K.DX / 1e3) + K.N / 2, 0, K.N - 1)), int(np.clip((px[0] - K.CX) / (K.DX / 1e3) + K.N / 2, 0, K.N - 1))
        ux, uy = -float(gx[j, i]), -float(gy[j, i]); q = max(np.hypot(ux, uy), 1e-9); ux, uy = ux / q, uy / q                 # out to sea
        # the fan's top: where the river, coming down, is .62 R from the shore; then it opens the way the river runs and the sea lies
        inside = np.clip(np.stack([(py - K.CY) / (K.DX / 1e3) + K.N / 2, (px - K.CX) / (K.DX / 1e3) + K.N / 2]).astype(int), 0, K.N - 1)
        deepness = cp.asnumpy(d[cp.asarray(inside[0]), cp.asarray(inside[1])])
        t0 = int(np.argmax(deepness > .62 * R)) if (deepness > .62 * R).any() else len(px) - 1
        ax, ay = px[t0], py[t0]
        shore = int(np.argmax(deepness > 0)); vx, vy = px[shore] - ax, py[shore] - ay; q = max(np.hypot(vx, vy), 1e-6)
        ux, uy = ux + vx / q, uy + vy / q; q = max(np.hypot(ux, uy), 1e-9); ux, uy = ux / q, uy / q
        e, f = (x - ax) * ux + (y - ay) * uy, (x - ax) * uy - (y - ay) * ux
        r, t = cp.hypot(e, f), cp.arctan2(f, e)
        # a rounded lobe, widest ahead, that runs back into the shore on both sides without a corner
        edge = R * (.34 + .66 * cp.maximum(cp.cos(.82 * cp.clip(t, -2.4, 2.4)), 0) ** .8 + .07 * cp.cos(5.5 * t + 1.3 * m) + .05 * K.noise(9, s)) - r
        b = cp.maximum(b, edge)
        arms = 3 + int(R > 22) + int(R > 36)
        wide = np.random.default_rng(s).uniform(.55, 1.1, arms); wide[arms // 2] = 1.15
        for a in range(arms):
            a0 = -.66 + 1.32 * a / (arms - 1)
            side = (t - a0 * step(-2, .7 * R, r)) * cp.maximum(r, 1) + (1.6 * K.noise(13, s + 1 + a) + .7 * K.noise(5, s + 11 + a)) * step(3, 14, r)
            bank = cp.minimum(1.0 + W * wide[a] - cp.abs(side), R * 1.16 - r + 2.5 * K.noise(9, s + 21))
            b = cp.where(cp.abs(t) < 1.2, cp.maximum(b, bank), b)
            b = cp.where((cp.abs(t) < 1.2) & (r < R * 1.3), cp.minimum(b, cp.abs(side) - W * wide[a]), b)
        lakes = 2.4 * (.80 - K.noise(6, s + 33, octaves=2))
        b = cp.where((edge > 1.5) & (r > .45 * R) & (cp.abs(t) < .85) & (R > 15), cp.minimum(b, lakes), b)                    # ponds between the arms
        lagoon = cp.maximum(lagoon, step(.25 * R, 2, -edge) * step(-1, 0, -edge) * step(1.3, 1.0, cp.abs(t)))
    return dict(d=b, low=1., shoal=lagoon)


KINDS = dict(fjords=fjords, skerries=skerries, delta=delta, cliffs=cliffs, coves=coves, drowned=drowned, barrier=barrier, straight=straight, gentle=gentle, ice=ice)

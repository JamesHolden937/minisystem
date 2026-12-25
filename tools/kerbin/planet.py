#!/usr/bin/env python3
"""The whole of Kerbin, offline: which coast and which mountains stand where, worked out from causes (rain, snow and woods: climate.py, waves.py: run them first). Nothing is placed by hand.

  .venv/bin/python tools/kerbin/planet.py     -> logs/procKerbin/planet.npz (rows from north, columns from longitude -180, 4.6 km a pixel at the equator) and planet{Coast,Mountains}.png
In: stock's height and biome maps (tools/stockMaps.py, stockBiomes.py) and the game's own air temperatures (air.py). Rules and reasons: notes/kerbin.md, "What stands where"."""
import os
import subprocess
import sys

import cupy as cp
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import region as K
from air import ICEAGE, warmth

W, H, R = 2048, 1024, 1500.              # grid, planet radius in km
OUT, HERE = K.BASE, K.HERE
PX = np.pi * R / H                       # km from row to row
lat = 90 - (np.arange(H) + .5) / H * 180
lon = (np.arange(W) + .5) / W * 360 - 180
step = K.step
rows = cp.asarray(np.cos(np.radians(lat)), cp.float32)[:, None]
AREA = cp.broadcast_to(rows * PX * PX, (H, W))
COAST = ["fjords", "skerries", "delta", "cliffs", "coves", "drowned", "barrier", "straight", "gentle", "ice"]
MOUNT = ["folds", "volcanic", "blocks", "massif", "lone", "worn", "tables"]


# ---- tools on the sphere --------------------------------------------------------------------------------------------------------------------------------------------------
def blur(a, km):
    """Gaussian of `km` on the ground at every latitude."""
    k = cp.fft.rfftfreq(W) * 2 * np.pi
    s = km / (PX * cp.maximum(rows, .02))
    a = cp.fft.irfft(cp.fft.rfft(cp.asarray(a, cp.float32), axis=1) * cp.exp(-.5 * (k[None] * cp.minimum(s, W / 4)) ** 2), W, axis=1)
    p = min(int(4 * km / PX) + 2, H)                                    # over the pole and down the other side
    far = cp.roll(a, W // 2, 1)
    q = K.soft(cp.concatenate([far[:p][::-1], a, far[-p:][::-1]]), (km / PX, 0), mode="nearest")
    return q[p:p + H].astype(cp.float32)


def points(mask):
    y, x = cp.nonzero(mask)
    return y, x, vec(cp.asarray(lat, cp.float32)[y], cp.asarray(lon, cp.float32)[x])


def vec(la, lo):
    la, lo = cp.radians(la), cp.radians(lo)
    return cp.stack([cp.cos(la) * cp.cos(lo), cp.cos(la) * cp.sin(lo), cp.sin(la)], -1).astype(cp.float32)


def distance(mask, k=2):
    """km to the nearest point of the mask, worked out on every k-th pixel."""
    P = points(edge(mask))[2] if bool((~mask).any()) else points(mask)[2]
    a, b = cp.meshgrid(cp.asarray(lat, cp.float32)[k // 2::k], cp.asarray(lon, cp.float32)[k // 2::k], indexing="ij")
    q = vec(a.ravel(), b.ravel())
    n = max(int(4e8 // max(len(P), 1)), 1)
    c = cp.concatenate([(q[i:i + n] @ P.T).max(1) for i in range(0, len(q), n)])
    d = (2 * R * cp.arcsin(cp.sqrt(cp.clip((1 - c) / 2, 0, 1)))).reshape(a.shape)
    d = K.zoom(cp.concatenate([d[:, -2:], d, d[:, :2]], 1), k, order=1, grid_mode=True, mode="nearest")[:, 2 * k:-2 * k]
    return cp.where(mask, 0, d).astype(cp.float32)


def edge(m):
    return m & ~(cp.roll(m, 1, 1) & cp.roll(m, -1, 1) & cp.concatenate([m[:1], m[:-1]]) & cp.concatenate([m[1:], m[-1:]]))


def bodies(mask):
    """Area in km2 of the connected piece each pixel belongs to."""
    k, n = K.label(mask, cp.ones((3, 3)))
    k = cp.asnumpy(k); up = np.arange(n + 1)

    def root(i):
        while up[i] != i:
            i = up[i]
        return i
    for a, b in {(a, b) for r in (-1, 0, 1) for a, b in zip(k[:, 0], np.roll(k[:, -1], r)) if a and b}:      # across longitude 180
        up[root(a)] = root(b)
    k = np.array([root(i) for i in range(n + 1)])[k]
    A = np.bincount(k.ravel(), cp.asnumpy(AREA).ravel(), n + 1); A[0] = 0
    return cp.asarray(A[k], cp.float32), cp.asarray(k)


def fan(la, lo, far, dirs, dists):
    """Pixels of map `far` seen from each point: (points, directions, distances)."""
    la, lo = cp.radians(la)[:, None, None], cp.radians(lo)[:, None, None]
    t, c = cp.asarray(dirs, cp.float32)[None, :, None], cp.asarray(dists / R, cp.float32)[None, None]
    a = cp.arcsin(cp.clip(cp.sin(la) * cp.cos(c) + cp.cos(la) * cp.sin(c) * cp.cos(t), -1, 1))
    o = lo + cp.arctan2(cp.sin(t) * cp.sin(c) * cp.cos(la), cp.cos(c) - cp.sin(la) * cp.sin(a))
    h, w = far.shape
    return far[cp.clip(((.5 - a / np.pi) * h).astype(cp.int32), 0, h - 1), ((o / (2 * np.pi) + .5) * w).astype(cp.int32) % w]


def field(km, seed, octaves=1):
    """Smooth random field on the globe, roughly -1..1, features about `km` wide."""
    out, a = 0, 1.
    for o in range(octaves):
        q = blur(cp.asarray(np.random.default_rng(seed * 100 + o).normal(size=(H, W)), cp.float32), km / 2 ** o / 5)
        q = q / cp.sqrt((q * q).mean(1, keepdims=True) + 1e-12)
        out = out + a * q; a *= .6
    return out * .6


GAIN = K.GAIN                            # the planet-wide ground has no hills narrower than its 4.6 km pixels: the finished ground stands this much higher on average


def ours(first=False):
    """OUR land on the 2048 x 1024 grid, m, 0 at sea: what every rule about height must use, never stock's map. rivers.py makes it; before its first run (or with first=True) stock's, shrunk to real mountains, stands in."""
    if not first and os.path.exists(f"{OUT}/rivers.npz"):
        return cp.asarray(np.load(f"{OUT}/rivers.npz")["height"], cp.float32) * GAIN
    return cp.maximum(load()[0].reshape(1024, 4, 2048, 4).mean((1, 3)), 0) * .33


# ---- the causes -----------------------------------------------------------------------------------------------------------------------------------------------------------
def load():
    h = K.turned(np.load(f"{K.ROOT}/logs/stockMaps/Kerbin/map.npz")["height"])                                 # 4096 x 8192, m, already x2.5
    b = np.load(f"{K.ROOT}/data/kerbin/biomes.npz")
    n = [str(s) for s in b["names"]]
    part = {s: cp.asarray((b["index"] == n.index(s)).astype(np.float32).reshape(1024, 2, 2048, 2).mean((1, 3))) for s in n}
    h = cp.asarray(h, cp.float32)
    # what lies below sea level is under water in the game, whatever the map paints: stock's shallows are painted Shores (4.5 % of the globe)
    under = (h <= 0).astype(cp.float32).reshape(1024, 4, 2048, 4).mean((1, 3)) * (1 - sum(part[k] for k in ("Ice Caps", "Northern Ice Shelf", "Southern Ice Shelf")))
    for k in part:
        if k != "Water" and "Ice" not in k:
            part[k] = part[k] * (1 - cp.clip(under / cp.maximum(1 - part["Water"], 1e-3), 0, 1)) if k != "Shores" else cp.maximum(part[k] - cp.maximum(under - part["Water"], 0), 0)
    part["Water"] = cp.maximum(part["Water"], under)
    total = cp.maximum(sum(part.values()), 1e-3)
    return h, {k: v / total for k, v in part.items()}


def way_up(z, k, km=150):
    """The way up from a mouth along the greatest branches of the traced rivers: latitude, longitude every 2 km or so, NaN after its end."""
    pts, first, into = z["points"], z["first"], z["into"]
    out, run = [], 0.
    while True:
        p = pts[first[k]:first[k + 1]][::-1]
        out.append(p[::5, :2]); run += .4 * len(p)
        up = np.nonzero(into == k)[0]
        if run > km or not len(up):
            break
        k = up[np.argmax([pts[first[u + 1] - 1, 2] for u in up])]
    out = np.concatenate(out)[:90]
    return np.concatenate([out, np.full((90 - len(out), 2), np.nan)]).astype(np.float32)


def shores(land_m, part, sea, net):
    """For every coast pixel (land beside water): what the place is like, averaged over some 40 km of shore."""
    land = ~sea
    coast = land & edge(land)
    y, x, P = points(coast)
    la, lo = cp.asarray(lat, cp.float32)[y], cp.asarray(lon, cp.float32)[x]
    dirs = np.radians(np.arange(0, 360, 10.))
    near = np.arange(5, 61, 5.)
    out = {k: [] for k in ("hill",)}
    seen = cp.where(sea, -1., cp.maximum(land_m, 1))
    for i in range(0, len(y), 4000):
        s = slice(i, i + 4000)
        q = fan(la[s], lo[s], seen, dirs, near); w = q <= 0
        dry = ~w[:, :, :6]
        out["hill"].append((cp.maximum(q[:, :, :6], 0) * dry).sum((1, 2)) / cp.maximum(dry.sum((1, 2)), 1))                 # mean height of OUR land within 30 km
    out = {k: cp.concatenate(v) for k, v in out.items()}
    wv = cp.asarray(np.load(f"{OUT}/waves.npz")["waves"])               # m, waves.py; on every second pixel's coast: take the nearest
    wy, wx = cp.nonzero(wv)
    W3, val = vec(cp.asarray(90 - (np.arange(512) + .5) / 512 * 180, cp.float32)[wy], ((wx + .5) / 1024 * 360 - 180).astype(cp.float32)), wv[wy, wx]
    out["wave"] = cp.concatenate([val[(P[i:i + 2000] @ W3.T).argmax(1)] for i in range(0, len(y), 2000)])
    out["cold"] = cp.asarray(warmth(cp.asnumpy(la)), cp.float32)
    out["luck"] = field(300, 31, 2)[y, x]
    out["ice"] = sum(blur(part[k], 25) for k in ("Ice Caps", "Northern Ice Shelf", "Southern Ice Shelf"))[y, x]
    # the river that matters: the greatest whose fan reaches here; a fan's radius grows with the root of the water
    last = net["first"][1:] - 1                                         # 15 km3 of water a year, like the Ebro: enough to build a delta
    ends = np.nonzero((net["into"] < 0) & (net["points"][last, 2] > 15e3))[0]
    ends = ends[np.argsort(-net["points"][last[ends], 2])]
    MP = vec(cp.asarray(net["points"][last[ends], 0]), cp.asarray(net["points"][last[ends], 1]))
    size = cp.asarray(net["points"][last[ends], 2]); fanr = 28 * cp.sqrt(size / 1e5)
    out["river"] = cp.zeros(len(y), cp.float32)
    keep = []
    for j in range(len(ends)):
        if all(float(MP[j] @ MP[k]) < np.cos(60 / R) for k in keep) and float((P @ MP[j]).max()) > np.cos(25 / R):
            keep.append(j)
    MP, size, fanr = MP[keep], size[keep], fanr[keep]
    d = 2 * R * cp.arcsin(cp.sqrt(cp.clip((1 - P @ MP.T) / 2, 0, 1)))
    out["river"] = cp.where(d < fanr[None] + 6, size[None], 0).max(1)

    def along(a, km, n=2000):
        """Averaged with the coast around."""
        r = []
        for i in range(0, len(y), n):
            g = cp.exp(((P[i:i + n] @ P.T) - 1) * (R / km) ** 2)
            r.append((g @ a) / (g.sum(1) if a.ndim == 1 else g.sum(1)[:, None]))
        return cp.concatenate(r)
    for k in ("hill", "wave"):
        out[k] = along(out[k], 30)
    # sand: what all rivers, small ones too, bring to this stretch, per km of shore (million tons a year, rivers.py); the waves carry it some 60 km along
    load = cp.asarray(net["mud"]); ry, rx, RP = points(sea & (load > 0)); q, km = load[ry, rx], PX * (1 + rows[y, 0]) / 2
    out["sand"] = cp.concatenate([(lambda a, b: (a @ q) / cp.maximum(b @ km, 1))(cp.exp(((P[i:i + 2000] @ RP.T) - 1) * (R / 60) ** 2), cp.exp(((P[i:i + 2000] @ P.T) - 1) * (R / 60) ** 2)) for i in range(0, len(y), 2000)])
    e = last[ends[keep]]
    return y, x, P, out, along, (net["points"][e, 0], net["points"][e, 1], cp.asnumpy(size), np.array([way_up(net, int(k)) for k in ends[keep]]))


def rank(a):
    r = cp.empty(len(a), cp.float32); r[cp.argsort(a)] = cp.linspace(0, 1, len(a), dtype=cp.float32)
    return r


def coasts(c, along, length):
    """One kind of shore for every coast pixel. Three questions decide: how high is the land behind it, how hard do the waves work on it, how much sand do the rivers bring. Cold and great rivers overrule them."""
    hill, wave, sand = rank(c["hill"]), c["wave"], rank(c["sand"])
    # our own sea floor: how far out the shallows reach, km. Rivers' sand builds them up, high land falls away steeply; the rest is chance. region.py builds it so
    shelf = cp.clip(9 + 24 * step(.35, .95, sand) - 6 * step(.5, 1, hill) + 13 * c["luck"], 4, 38)
    # where rivers bring plenty, waves build beaches in front of the hills and quiet bays silt up; only the steepest coasts stay rock
    sandy = step(.62, .80, sand) * step(.98, .94, hill)
    low, high = step(.45, .35, hill), step(.68, .78, hill)
    mid = 1 - low - high
    low, mid, high = cp.maximum(low, sandy), mid * (1 - sandy), high * (1 - sandy)
    open_ = step(.35, .55, wave)                                        # m: about half of Kerbin's shores have waves over .47
    s = cp.zeros((len(hill), len(COAST)), cp.float32)
    put = lambda k, v: s.__setitem__((slice(None), COAST.index(k)), v)
    glac = step(ICEAGE + .7, ICEAGE - .7, c["cold"])                    # ice reached the sea here in an ice age
    put("ice", 9 * step(.3, .6, c["ice"]))
    put("delta", 5 * (c["river"] > 0) * step(.80, .55, wave) * (1 - high * .7) * (1 - .8 * glac))
    put("fjords", 3 * glac * step(.42, .52, hill))
    put("skerries", 3 * glac * step(.52, .42, hill))
    put("cliffs", high * open_)
    put("coves", mid * open_)
    put("drowned", cp.maximum(mid, high) * (1 - open_))
    put("barrier", low * open_ * step(17, 22, shelf) * 1.2)
    put("straight", low * open_ * step(22, 17, shelf) * 1.2)
    put("gentle", low * (1 - open_))
    for km in (35, 35):                                                 # a kind holds for a stretch, not for a pixel
        s = along(s, km)
        one = s.argmax(1)
        s = cp.eye(len(COAST), dtype=cp.float32)[one]
    return one, dict(hill=hill, wave=wave, sand=sand, shelf=shelf)


def mountains(part, sea):
    """What pushed the high ground up. Every range of stock's mountain biome gets one origin, from its own shape and its distance to the water; foothills follow their range."""
    M, HL = part["Mountains"], part["Highlands"]
    land = ~sea
    d = distance(~sea, 2)                                               # from the sea to the shore
    core = sea & (d > 130)
    wide = sea & (distance(core, 2) < 150)                              # open sea: a circle of 130 km fits in; the rest is straits and gulfs
    dopen, dgulf = distance(wide, 2), distance(sea & ~wide & (bodies(sea)[0] > 8e3), 2)
    near = blur(M, 60)
    _, k = bodies((blur(M, 14) > .27) & land)
    i = K.distance_transform_edt(k == 0, return_indices=True)[1]
    follow = cp.asnumpy(cp.where(near > .035, k[i[0], i[1]], 0))        # the range each foothill belongs to
    k, w, do, dg = (cp.asnumpy(v) for v in (k, M * AREA, dopen, dgulf))
    ids = np.nonzero(np.bincount(k.ravel(), w.ravel()) > 300)[0]; ids = ids[ids > 0]
    P = cp.asnumpy(vec(*cp.meshgrid(cp.asarray(lat, cp.float32), cp.asarray(lon, cp.float32), indexing="ij")))
    order = np.argsort(k.ravel(), kind="stable"); cut = np.searchsorted(k.ravel()[order], np.arange(k.max() + 2))
    own, axis, table = np.full(k.max() + 1, -1), np.zeros((k.max() + 1, 3)), []
    for j in ids:
        q = order[cut[j]:cut[j + 1]]; a = w.ravel()[q]; p = P.reshape(-1, 3)[q].astype(float); c = np.average(p, 0, a); c /= np.linalg.norm(c)
        t = p - np.outer(p @ c, c); e, v = np.linalg.eigh((t * a[:, None]).T @ t / a.sum())
        size, ratio, L = a.sum(), (e[2] / max(e[1], 1e-12)) ** .5, 4 * e[2] ** .5 * R
        o, g = np.average(do.ravel()[q], None, a), np.average(dg.ravel()[q], None, a)
        kind = "lone" if size < 3500 else "blocks" if g < 150 and g < o else "volcanic" if o < 260 and ratio > 1.4 else "folds" if ratio > 1.7 else "massif"
        own[j], axis[j] = MOUNT.index(kind), v[:, 2]
        table.append((size, L, L / ratio, kind, np.degrees(np.arcsin(c[2])), np.degrees(np.arctan2(c[1], c[0])), o, g, [np.degrees((np.arcsin(m[2]), np.arctan2(m[1], m[0]))) for m in (c * np.cos(b) + v[:, 2] * np.sin(b) for b in np.linspace(-.42, .42, 9) * L / R)]))
    table.sort(reverse=True)
    print("ranges:", {m: sum(t[3] == m for t in table) for m in MOUNT[:5]})
    for t in table[:14]:
        print(f"  {t[0] / 1e3:5.0f}k km2, {t[1]:4.0f} x {t[2]:3.0f} km at {t[4]:5.1f} {t[5]:6.1f}, {t[6]:4.0f} km from open sea, {t[7]:4.0f} from a gulf: {t[3]}")
    # the way its ridges run: the range's long axis, as an angle from east towards north
    A = axis[follow]; la, lo = np.radians(lat)[:, None], np.radians(lon)[None]
    trend = np.arctan2(-A[..., 0] * np.sin(la) * np.cos(lo) - A[..., 1] * np.sin(la) * np.sin(lo) + A[..., 2] * np.cos(la), -A[..., 0] * np.sin(lo) + A[..., 1] * np.cos(lo))
    dry = cp.asnumpy(blur(part["Deserts"] + part["Badlands"], 25)) > .45
    one = np.where(dry, MOUNT.index("tables"), np.where((follow > 0) & (own[follow] >= 0), own[follow], MOUNT.index("worn")))
    keep = cp.asnumpy(land & ((M + HL + part["Deserts"] + part["Badlands"]) > .3))
    return cp.asarray(np.where(keep, one, -1)), trend.astype(np.float32), [t[8] for t in table if t[3] in ("folds", "volcanic", "blocks")]


# ---- pictures -------------------------------------------------------------------------------------------------------------------------------------------------------------
CC = dict(fjords=(95, 60, 200), skerries=(190, 120, 235), delta=(20, 150, 60), cliffs=(225, 40, 40), coves=(245, 140, 30), drowned=(0, 150, 175), barrier=(250, 215, 40), straight=(255, 120, 170), gentle=(120, 85, 50), ice=(255, 255, 255))
CN = dict(fjords="Fjords", skerries="A thousand low islands", delta="River deltas", cliffs="Cliffs", coves="Coves and headlands", drowned="Drowned river valleys", barrier="Strip islands", straight="Long straight beaches", gentle="Quiet gentle shore", ice="Ice front")
MC = dict(folds=(60, 90, 200), volcanic=(215, 50, 40), blocks=(240, 150, 30), massif=(120, 60, 150), lone=(250, 60, 170), worn=(90, 150, 80), tables=(225, 190, 90))
MN = dict(folds="Folded ranges", volcanic="Coast ranges with volcanoes", blocks="Tilted blocks along gulfs", massif="High massifs", lone="Lone mountains", worn="Old worn hills", tables="Table mountains, canyons")
F = lambda s: ImageFont.truetype(next(p for p in ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/noto/NotoSans-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf") if os.path.exists(p)), s)


def ground(h, sea):
    gx = (cp.roll(h, -1, 1) - cp.roll(h, 1, 1)); gy = cp.gradient(h)[0]
    l = cp.clip(.86 + (-gx * .5 - gy) / 9000, .62, 1.05)[None]
    return cp.where(sea[None], cp.asarray([.55, .66, .76])[:, None, None], cp.asarray([.84, .85, .80])[:, None, None] * l)


def finish(img, title, legend, name, dots=(), lines=()):
    im = Image.fromarray(cp.asnumpy((cp.clip(img, 0, 1) * 255).astype(cp.uint8).transpose(1, 2, 0))).resize((W, H), Image.LANCZOS)
    full = Image.new("RGB", (W, H + 150), (24, 26, 30)); full.paste(im, (0, 60)); g = ImageDraw.Draw(full)
    g.text((20, 12), title, font=F(28), fill=(240, 240, 240))
    x, y = 20, H + 72
    for text, col in legend:
        w = g.textlength(text, font=F(21)) + 52
        if x + w > W - 10:
            x, y = 20, y + 36
        g.rectangle((x, y + 3, x + 24, y + 22), fill=col, outline=(200, 200, 200)); g.text((x + 32, y), text, font=F(21), fill=(230, 230, 230)); x += w + 14
    for l in lines:
        q = [((b + 180) / 360 * W, (90 - a) / 180 * H + 60) for a, b in l]
        if max(x for x, _ in q) - min(x for x, _ in q) < W / 2:
            g.line(q, fill=(0, 0, 0), width=3)
    for la, lo, text in dots:
        X, Y = (lo + 180) / 360 * W, (90 - la) / 180 * H + 60
        g.ellipse((X - 7, Y - 7, X + 7, Y + 7), outline=(0, 0, 0), width=3); g.text((X + 11, Y - 12), text, font=F(19), fill=(0, 0, 0), stroke_width=3, stroke_fill=(255, 255, 255))
    full.save(f"{OUT}/{name}.png")


def main():
    high, part = load()
    if not os.path.exists(f"{OUT}/rivers.npz"):
        sys.exit("run climate.py, waves.py and rivers.py first")
    net = dict(np.load(f"{OUT}/rivers.npz"))
    sea = cp.asarray(net["sea"]) & (part["Ice Caps"] + part["Northern Ice Shelf"] + part["Southern Ice Shelf"] < .4); land = ~sea      # there the ice counts as an outlet, here as land
    river = cp.asarray(net["water"])
    h = ours()
    y, x, P, c, along, mouths = shores(h, part, sea, net)
    kind, ranks = coasts(c, along, None)
    length = PX * cp.where(rows[y, 0] > 0, (1 + rows[y, 0]) / 2, 1)                                             # km of shore a pixel stands for, roughly
    share = cp.asnumpy(cp.bincount(kind, length, len(COAST))); print("shore, share of its length:", ", ".join(f"{n} {v:.0%}" for n, v in zip(COAST, share / share.sum())))
    mount, trend, ridges = mountains(part, sea)
    a = cp.asnumpy(cp.bincount(mount[mount >= 0], AREA[mount >= 0], len(MOUNT))); print("high and dry land:", ", ".join(f"{n} {v:.0%}" for n, v in zip(MOUNT, a / a.sum())))
    # where each kind stands purest: the places to look at it
    pure = along(cp.eye(len(COAST), dtype=cp.float32)[kind], 130)
    beside = K.distance_transform_edt(~(sea & (bodies(sea)[0] > 4e5)))[y, x] < 3                              # on the ocean, not on a lake
    big = (bodies(~sea)[0][y, x] > 1.5e5) & (cp.abs(cp.asarray(lat)[y]) < 76) & beside      # on a mainland, not on a speck where one kind goes all the way round
    best = {k: int((pure[:, i] * big).argmax()) for i, k in enumerate(COAST)}
    samples = {k: (float(lat[int(y[i])]), float(lon[int(x[i])])) for k, i in best.items()}
    print("purest places:", ", ".join(f"{k} {samples[k][0]:.0f} {samples[k][1]:.0f} ({float(pure[i, COAST.index(k)]):.0%})" for k, i in best.items()))
    print("rivers with a fan:", len(mouths[0]), " greatest:", [(round(float(p)), round(float(q)), f"{s / 1e3:.0f}k km2") for p, q, s in list(zip(*mouths[:3]))[:6]])
    K_ = cp.full((H, W), -1, cp.int8); K_[y, x] = kind.astype(cp.int8)

    def field_(a):
        f = cp.zeros((H, W), cp.float32); f[y, x] = a
        return cp.asnumpy(f)
    np.savez_compressed(f"{OUT}/planet.npz", coast=cp.asnumpy(K_), mount=cp.asnumpy(mount).astype(np.int8), trend=trend, river=cp.asnumpy(river), sea=cp.asnumpy(sea), kinds=COAST, mounts=MOUNT,
                        hill=field_(ranks["hill"]), wave=field_(ranks["wave"]), sand=field_(ranks["sand"]), shelf=field_(ranks["shelf"]), mouths=np.stack(mouths[:3], 1), paths=mouths[3], samples=np.array([samples[k] for k in COAST]))
    # pictures
    base = ground(h * 3, sea)
    ksc = (K.LAT, K.LON, "Space center")
    img = base.copy(); near = cp.full((H, W), -1)
    for r in range(4):                                                  # a band of colour along the shore
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= r * r + 1 and max(abs(dx), abs(dy)) == r:
                    t = (cp.clip(y + dy, 0, H - 1), (x + dx) % W); m = near[t] < 0; near[t[0][m], t[1][m]] = kind[m]
    img = cp.where(near[None] >= 0, cp.asarray([CC[k] for k in COAST], cp.float32)[cp.maximum(near, 0)].transpose(2, 0, 1) / 255, img)
    finish(img, "Kerbin's shores, worked out from land height, waves, sand, cold and rivers", [(CN[k], CC[k]) for k in COAST], "planetCoast", [ksc] + [(v[0], v[1], "sample") for v in samples.values()])
    img = cp.where(mount[None] >= 0, .30 * base + .70 * cp.asarray([MC[k] for k in MOUNT], cp.float32)[cp.maximum(mount, 0)].transpose(2, 0, 1) / 255, base)
    finish(img, "Where Kerbin's kinds of mountains stand (black lines: the way the ridges run)", [(MN[k], MC[k]) for k in MOUNT], "planetMountains", [ksc], ridges)
    for k, v in {"space center": (K.LAT, K.LON), "100 km north": (3.9, -73.6), "100 km south": (-3.9, -76.4)}.items():
        i = int((P @ vec(cp.asarray([v[0]], cp.float32), cp.asarray([v[1]], cp.float32))[0]).argmax())
        print(f"  {k:13} {COAST[int(kind[i])]:9} height rank {float(ranks['hill'][i]):.2f}, waves {float(ranks['wave'][i]):.2f} m, shallows {float(ranks['shelf'][i]):.0f} km, sand rank {float(ranks['sand'][i]):.2f}")


if __name__ == "__main__":
    main()

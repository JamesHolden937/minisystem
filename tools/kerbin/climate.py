#!/usr/bin/env python3
"""Kerbin's rain and what it lets grow, offline: winds carry water off the sea, rising ground wrings it out, land gives part of it back.

  .venv/bin/python tools/kerbin/climate.py          Kerbin -> logs/procKerbin/climate.npz (rows from north, columns from longitude -180, 9 km a pixel) and climate.png
  .venv/bin/python tools/kerbin/climate.py earth    the same simulation on the real Earth's map against measured rain at 52 places
  .venv/bin/python tools/kerbin/climate.py tune     looks for better KNOBS on Earth (never on Kerbin)
In: the coast and OUR land's heights (planet.ours(): run rivers.py and this in turn twice), temperature (air.py), the planet's radius and day. Rules, numbers, limits: notes/kerbin.md, "Climate"."""
import os
import sys

import cupy as cp
import numpy as np
from PIL import Image, ImageDraw

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import air
import planet as P
from region import map_coordinates, step, turned

DAY, YEAR = 86400., 365.                 # rain is given per Earth year, to compare
# sink: share of the air's water that follows converging low winds; calm, storm: mixing by weather in the tropics and in the westerlies, 0..1; wet: evaporation; back: share of its rain land gives back;
# drizzle: rain out of air that is not full; gyre: highs over the oceans, monsoon: hot land draws air in, cold land pushes it out, m/s; full: humidity where it pours; lift: rain where wind climbs;
# trade, west: low winds, m/s; cap: how strongly sinking air holds rain back (air that drifts towards the equator sinks, towards the pole it rises: Sverdrup); sharp: how suddenly rain sets in as the air fills up; block: share of the damp low air that goes
# round high ground instead of over it; over: how much of the way the air turns straight into a low. Tuned on Earth.
KNOBS = dict(sink=.5, calm=.05, storm=.3, wet=.047, back=.81, drizzle=.72, gyre=14., monsoon=.15, full=.97, lift=1.6, trade=8., west=3.3, over=.09, cap=2.2, block=1., sharp=2.)


class Planet:
    def __init__(self, radius, spin, warmth, z, sea, storm=65., seasons=(0.,), wander=0.):
        """z: ground in m (sea 0), rows from north; warmth(lat, z, season) in C; seasons: latitudes the sun's belt stands over in turn."""
        self.H, self.W = z.shape
        self.R, self.spin, self.warmth, self.z, self.sea, self.storm, self.seasons, self.wander = radius, spin, warmth, np.asarray(z, np.float32), cp.asarray(sea), storm, seasons, wander
        self.lat = 90 - (np.arange(self.H) + .5) / self.H * 180
        self.hadley = np.degrees(np.sqrt(5 / 3 * 9.81 * 9000 * .2) / (spin * radius))       # how far the trade winds reach (Held and Hou)

    def grid(self):
        P.W, P.H, P.PX, P.R = self.W, self.H, np.pi * self.R / 1e3 / self.H, self.R / 1e3    # planet.py's blur() on this globe
        P.rows = cp.asarray(np.cos(np.radians(self.lat)), cp.float32)[:, None]

    def winds(self, belt, K):
        """Low winds in m/s, eastward and northward, and how fast they part (1/s): the belts of the latitude, meeting at `belt`, and the air round highs and lows. Oceans hold the highs of the horse
        latitudes; land is a low where the sun stands high and a high in winter."""
        a, s = np.abs(self.lat - belt), np.sign(self.lat - belt)
        h, top = self.hadley, self.storm
        bump = lambda p, q: np.where((a >= p) & (a < q), np.sin(np.pi * np.clip((a - p) / (q - p), 0, 1)), 0)
        trade, west, polar = bump(0, h), bump(h, top), bump(top, 90 + abs(belt) + 1)
        u = -.45 * K["trade"] * np.exp(-(a / 12) ** 2) - K["trade"] * trade + K["west"] * west - 3 * polar
        v = s * (-.45 * K["trade"] * trade + .15 * K["west"] * west - .5 * polar)
        col = lambda q: cp.asarray(q, cp.float32)[:, None]
        scale = self.R / 1e3 / 6371
        ocean = P.blur(self.sea, 700 * scale); ocean = ocean - ocean.mean(1, keepdims=True)
        heat = np.sin(np.radians(self.lat)) * np.sign(belt) * min(abs(belt) / 5, 1) if belt else 0 * self.lat
        press = K["gyre"] * ocean * col(np.exp(-((np.abs(self.lat) - h) / 14) ** 2) * np.tanh((self.lat / 12) ** 2)) + K["monsoon"] * ocean * col(np.clip(2 * heat, -1, 1))
        cos = cp.maximum(P.rows, .1)
        m = 700 * scale / P.PX                                            # so that the knobs are winds, roughly
        gx, gy = (cp.roll(press, -1, 1) - cp.roll(press, 1, 1)) / 2 / cos * m, -cp.gradient(press)[0] * m
        turn = col(np.clip(self.lat / 12, -1, 1))                         # clockwise round a high in the north; at the equator straight down the slope
        straight = K["over"] + (1 - K["over"]) * (1 - cp.abs(turn))
        U, V = col(u) - turn * gy - straight * gx, col(v) + turn * gx - straight * gy
        VC = V * P.rows
        part = ((cp.roll(U, -1, 1) - cp.roll(U, 1, 1)) / 2 - cp.gradient(VC)[0]) / cos / (np.pi * self.R / self.H)
        part = P.blur(part, 330 * scale)
        rises = P.blur((V - col(v)) * cp.sign(col(self.lat)), 250 * scale) / 4 - part / 1.5e-6 * scale     # 1: as strong as in the rain belts, -1: as in the driest coasts
        return U, V, part, cp.clip(cp.exp(K["cap"] * cp.clip(rises, -4, 1.5)), .01, 3), west


    def rain(self, days=40, dt=10800., **knobs):
        """Rain in mm a year and how full of water the air is (0..1)."""
        self.grid()
        K = {**KNOBS, **knobs}
        H, W, sea, m = self.H, self.W, self.sea, np.pi * self.R / self.H
        y, x = cp.meshgrid(cp.arange(H, dtype=cp.float32), cp.arange(W, dtype=cp.float32), indexing="ij")
        cos = np.maximum(np.cos(np.radians(self.lat)), .05)
        ground = P.blur(cp.asarray(self.z), 60); high = cp.asnumpy(ground)       # what the wind feels, the same on fine and coarse maps
        wrap = lambda q: cp.concatenate([q[:, -2:], q, q[:, :2]], 1)
        total, humid, weight = 0, 0, 0
        # where in its range the rain belt mostly stands differs from meridian to meridian, as on Earth: no ruler line across the continents
        lon = np.arange(W) / W * 2 * np.pi; g = np.random.default_rng(12); lean = sum(g.normal() / k ** .5 * np.sin(k * lon + g.uniform(0, 6.28)) for k in range(1, 9)); lean = lean / np.abs(lean).max() * max(np.abs(self.seasons).max(), 0) * self.wander
        for belt in self.seasons:
            u, v, part, free, west = self.winds(belt, K)
            t = self.warmth(self.lat[:, None], high, belt)
            full = cp.asarray(2.1 * 6.112 * np.exp(17.62 * t / (243.1 + t)), cp.float32)          # mm of water in a full column of air over this ground
            speed = cp.hypot(u, v) + 2
            back = cp.stack([y + v / m * dt, x - u / cp.asarray(m * cos, cp.float32)[:, None] * dt])
            sinking = part * K["sink"]
            sun = cp.asarray(5.5 * np.clip(np.cos(np.radians(self.lat - 1.5 * belt)), 0, 1) ** 1.3, cp.float32)[:, None]      # mm a day that sunshine can lift from wet, green land
            ice = step(cp.float32(-1.), cp.float32(-6.), cp.asarray(self.warmth(self.lat[:, None], 0. * self.z[:, :1], belt), cp.float32))
            storm = cp.asarray(west ** .5, cp.float32)[:, None]
            stir = cp.clip(K["calm"] + (K["storm"] - K["calm"]) * storm, 0, 1)
            rise = cp.maximum(u * (cp.roll(ground, -1, 1) - cp.roll(ground, 1, 1)) / 2 / cp.asarray(m * cos, cp.float32)[:, None] - v * cp.gradient(ground)[0] / m, 0)
            up = map_coordinates(wrap(ground), cp.stack([back[0], back[1] % W + 2]), order=1, mode="nearest")
            over = 1 - K["block"] * (1 - cp.exp(-cp.maximum(ground - up, 0) / 2500))
            w, n = .6 * full, int(days * DAY / dt)
            fell = cp.full((H, W), 2., cp.float32); got = cp.zeros((H, W), cp.float32); damp = got.copy()
            for i in range(n):
                w = map_coordinates(wrap(w), cp.stack([back[0], back[1] % W + 2]), order=1, mode="nearest") * over
                w = P.blur(w, 22)
                w = w + (P.blur(w, 170 * (dt / 10800) ** .5) - w) * stir                       # weather: about 1.3 million m2/s of mixing at most
                pot = K["wet"] * speed * cp.maximum(full - w, 0)
                give = cp.where(sea, pot * (1 - .9 * ice), cp.minimum(K["back"] * fell, sun))
                w = w * (1 - cp.clip(sinking * dt, -.4, .4)) + give * dt / DAY
                rh = w / full
                fall = cp.maximum(w - K["full"] * full, 0) / (.35 * DAY) * cp.minimum(free, 1) + w * cp.clip(rh, 0, 1.2) ** K["sharp"] * (K["drizzle"] * (.6 + .8 * storm) / DAY * free + K["lift"] * rise / 2500 * cp.minimum(free, 1))
                fall = cp.minimum(fall * dt, .8 * w)
                w = w - fall
                fell += (fall * DAY / dt - fell) * .05
                if i >= n // 2:
                    got += fall * DAY / dt / (n - n // 2); damp += rh / (n - n // 2)
            share = cp.asarray(np.exp(-((belt - lean) / 4.5) ** 2) if self.wander else np.ones(W), cp.float32)[None]
            total, humid, weight = total + got * share, humid + damp * share, weight + share
        return total / weight * YEAR, humid / weight


# measured rain, mm a year, from memory of climate tables, rounded: good to some 20 %
PLACES = """Manaus -3 -60 2300;Belem -1.5 -48.5 2900;Kisangani .5 25 1700;Borneo 1 114 3200;New Guinea -5 143 3000;Lagos 6.5 3.4 1500;Assam 25 92 3000;Sahara 23 10 20;Cairo 30 31 25;Riyadh 24.7 46.7 100;Nairobi -1.3 36.8 900
Kalahari -24 21 250;Namib -23 15 30;Cape Town -33.8 18.8 550;Alice Springs -23.7 133.9 280;Darwin -12.7 131 1700;Sydney -33.8 150.8 1100;Perth -32 116.1 750;Atacama -23 -69 10;Lima -12 -76.8 15;Buenos Aires -34.6 -58.7 1100
Puerto Montt -41.5 -72.8 1800;Patagonia -46 -69 180;Miami 26 -80.6 1550;New Orleans 30.2 -90 1600;New York 41 -74 1200;Denver 39.7 -104.9 380;Las Vegas 36 -115 105;Seattle 47.5 -122 1000;Bergen 60.4 5.8 2200;London 51.5 -.3 600
Moscow 55.7 37.6 690;Madrid 40.4 -3.7 430;Novosibirsk 55 83 430;Yakutsk 62 130 240;Gobi 43 105 130;Taklamakan 39 83 40;Tibet 33 88 200;Shanghai 31 120.8 1150;Tokyo 35.8 139.5 1500;Delhi 28.6 77 750;Mumbai 19 73.2 2200
Winnipeg 50 -97 520;Vancouver Island 49.8 -125.8 3000;Chicago 41.8 -88.2 930;Dakar 14.7 -17 450;Khartoum 15.6 32.5 130;Mexico City 19.4 -99 820;Greenland 72 -40 150;Antarctica -80 0 50;Kampala .5 32.3 1250;Nagpur 21 79 1050"""


def earth(w=1024):
    import earthCheck
    k = 16384 // w
    a = np.fromfile(earthCheck.EARTH, "<u2", offset=128, count=8192 * 16384).reshape(8192, 16384)[::-1].reshape(w // 2, k, w, k).mean((1, 3)).astype(np.float32) / 65535 * 19519.46 - 10919
    a = turned(a)
    la = 90 - (np.arange(w // 2) + .5) / (w // 2) * 180
    sea = a <= 0
    sea[la < -70] = False                                                 # ice on the Ross and Weddell seas counts as land

    def warmth(lat, z, season):
        return 27.5 - 44 * np.sin(np.radians(lat)) ** 2 - 14 * (lat < -65) + 1.6 * season * np.sin(np.radians(lat)) - 6.0e-3 * z
    return Planet(6371e3, 7.292e-5, warmth, np.maximum(a, 0) * ~sea, sea, seasons=(8., 1.5, -5.))


def score(p, rain, show=False):
    r, true, name = cp.asnumpy(rain), [], []
    got = []
    for s in PLACES.replace("\n", ";").split(";"):
        f = s.split(); la, lo, mm = map(float, f[-3:])
        j, i = int((90 - la) / 180 * p.H), int((lo + 180) / 360 * p.W) % p.W
        got.append(r[max(j - 1, 0):j + 2, max(i - 1, 0):i + 2].mean()); true.append(mm); name.append(" ".join(f[:-3]))
    a, b = np.log10(np.maximum(got, 10)), np.log10(np.maximum(true, 10))
    rank = lambda q: np.argsort(np.argsort(q)).astype(float)
    if show:
        print("  ".join(f"{n} {g:.0f} ({t:.0f})" for n, g, t in zip(name, got, true)))
    la = np.array([float(q.split()[-3]) for q in PLACES.replace('\n', ';').split(';')]) if show else 0
    if show:                                                              # how good a guess from the latitude alone would be
        c = np.polyfit(np.abs(la) / 90, b, 4); d = np.polyval(c, np.abs(la) / 90) - b
        print(f"best guess from latitude alone, fitted to these very places: a factor {10 ** float(np.sqrt((d ** 2).mean())):.2f}, {(np.abs(d) < .301).mean():.0%} within a factor 2")
    return float(np.sqrt(((a - b) ** 2).mean())), float(np.corrcoef(rank(a), rank(b))[0, 1]), float((np.abs(a - b) < .301).mean())


def tune(rounds=int(os.environ.get("ROUNDS", 110))):
    p, rng = earth(int(os.environ.get("GRID", 256))), np.random.default_rng(int(os.environ.get("SEED", 1)))
    lim = dict(sink=(.1, 1.), calm=(.05, 1.), storm=(.3, 1), wet=(.015, .06), back=(.4, .9), drizzle=(.05, 1.5), gyre=(0, 14), monsoon=(0, 14), full=(.7, .97), lift=(.0, 2.), trade=(3., 8.), west=(1.5, 8.), over=(.05, .7), cap=(0, 2.2), block=(0, 1), sharp=(2, 10))
    best, cost = dict(KNOBS), 9.
    for i in range(rounds):
        k = {n: float(np.clip(best[n] * np.exp(rng.normal() * (.35 if i < rounds / 2 else .15) * (rng.random() < .5)), *lim[n])) for n in best} if i else best
        e, c, _ = score(p, p.rain(days=24, dt=14400., **k)[0])
        if e - .3 * c < cost:
            best, cost = k, e - .3 * c
            print(i, f"error x{10 ** e:.2f}, rank agreement {c:.2f}", {n: round(v, 3) for n, v in k.items()}, flush=True)


def kerbin(w=1024):
    part, land_m = P.load()[1], P.ours()
    k = lambda a: a.reshape(w // 2, a.shape[0] // (w // 2), w, a.shape[1] // w).mean((1, 3))
    part = {n: k(a) for n, a in part.items()}
    sea = part["Water"] >= .5
    # no tilt, so no seasons; the belt of rain only wanders with the weather
    return Planet(1500e3, 2 * np.pi / 32252.5, lambda lat, z, season: air.warmth(lat, z), cp.asnumpy(cp.where(sea, 0, cp.maximum(k(land_m), 0))), sea, seasons=(-9., -6., -3., 0., 3., 6., 9.), wander=.85), part


def versus(p, part, rain, what):
    l, area, land = cp.asarray(np.abs(p.lat))[:, None], cp.broadcast_to(P.rows, rain.shape), ~p.sea
    mean = lambda m: float((rain * area)[m].sum() / area[m].sum())
    print(f"{what}: land {mean(land):.0f} mm a year, sea {mean(~land):.0f}")
    print("  land by latitude: " + "  ".join(f"{a}-{a + 10}: {mean(land & (l >= a) & (l < a + 10)):.0f}" for a in range(0, 90, 10)))
    print("  by stock's biome: " + "  ".join(f"{n} {mean(part[n] > .5):.0f}" for n in ("Grasslands", "Highlands", "Mountains", "Shores", "Deserts", "Badlands", "Tundra")))
    dry = part["Deserts"] + part["Badlands"]
    q = cp.sort(rain[land & (l < 25) & (dry < .1)])
    for n in ("Deserts", "Badlands"):
        print(f"  stock's {n.lower()} are drier than {1 - float((cp.searchsorted(q, rain[part[n] > .5]) / len(q)).mean()):.0%} of the other land within 25 deg of the equator (50 % = chance)")


# ---- what the climate lets lie and grow -------------------------------------------------------------------------------------------------------------------------------------
# Stock's biome map is taken as an observation: rain is held inside what each biome needs to look as it does, mm a year. The simulation decides everything within.
RANGE = dict(Grasslands=(500, 4000), Highlands=(900, 4000), Mountains=(500, 4000), Shores=(400, 4000), Deserts=(10, 110), Badlands=(20, 200), Tundra=(120, 500))
MELT = 4.                                # mm of water a day that melt per degree above freezing
THIN, AIRY = .67, .80                    # kg/m3: air too thin for any tree (Earth's highest stand near 5 km), and thick enough for closed woods (up to about 3.9 km there)


def held(rain, part):
    lo = sum(P.blur(part[n], 25) * np.log(v[0]) for n, v in RANGE.items()); hi = sum(P.blur(part[n], 25) * np.log(v[1]) for n, v in RANGE.items())
    k = sum(P.blur(part[n], 25) for n in RANGE)
    none = k < .02                                                         # open sea and ice: as simulated
    k = cp.maximum(k, .02)
    return cp.where(none, rain, cp.clip(rain, cp.exp(lo / k), cp.exp(hi / k)))


def snowline(la, rain):
    """Height in m above which more snow falls than melts. Every day thaws a little where the mean is just under freezing, so dry mountains need more cold than wet ones."""
    z = np.arange(0, 9001, 50.)
    out = np.zeros(rain.shape, np.float32)
    for j, a in enumerate(la):
        t, swing = air.warmth(a, z), np.maximum(air.at("sunMult", z) * air.at("latSunMult", abs(a)) / 2, .05)
        c = np.clip(t / swing, -1, 1)
        thaw = np.where(t >= swing, t, swing / np.pi * (np.sqrt(1 - c * c) + c * np.arccos(-c)))       # mean of the hours above freezing, C
        out[j] = np.interp(-rain[j], -thaw * MELT * YEAR, z)
    return out


def treeline(la):
    """Height in m where trees end, by latitude: too cold or air too thin; and which of the two."""
    z = np.arange(0, 9001, 50.)
    cold = np.array([air.level(a, air.TREES) for a in la])
    thin = np.array([np.interp(-(THIN + AIRY) / 2, -air.density(a, z), z) for a in la])
    return np.minimum(cold, thin), thin < cold


def moist(la, z, rain):
    """0: too dry for any tree, 1: wet enough for closed woods. Rain against what the warmth can evaporate (Holdridge's life zones)."""
    q = np.clip((rain / (58.93 * np.clip(air.warmth(la, z), 1, 30)) - .30) / .70, 0, 1)
    return q * q * (3 - 2 * q)


def woods(la, z, rain):
    """How much of the ground trees could cover, 0..1, from rain, cold and thin air."""
    t = air.warmth(la, z)
    s = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
    return moist(la, z, rain) * s(air.TREES - 1, air.TREES + 2.5, t) * s(THIN, AIRY, air.density(la, z))


def draw(p, part, rain, wood, line):
    F, W, H = P.F, p.W, p.H
    l = np.log10(np.maximum(rain, 10)); k = np.clip((l - 1) / (np.log10(4000) - 1), 0, 1)[..., None]
    stops = np.array([[.93, .82, .58], [.86, .86, .55], [.45, .75, .50], [.15, .50, .72], [.10, .20, .55]]); q = k[..., 0] * 4; i = np.clip(q.astype(int), 0, 3)
    a = stops[i] + (stops[i + 1] - stops[i]) * (q - i)[..., None]
    sea = cp.asnumpy(p.sea)
    shade = np.clip(1 + (np.roll(p.z, 1, 1) - np.roll(p.z, -1, 1) + np.gradient(p.z)[0] * -1.) / 1500, .7, 1.25)[..., None]
    a = np.where(sea[..., None], a * .45 + .12, a * shade)
    tint = dict(Grasslands=(104, 158, 62), Highlands=(98, 132, 72), Mountains=(126, 118, 104), Shores=(150, 165, 95), Deserts=(221, 203, 153), Badlands=(190, 120, 80), Tundra=(140, 140, 105), Water=(24, 51, 94))
    tint.update({n: (150, 150, 145) for n in ("Ice Caps", "Northern Ice Shelf", "Southern Ice Shelf")})
    b = sum(cp.asnumpy(part[n])[..., None] * np.array(v) / 255 for n, v in tint.items())
    grass = cp.asnumpy(part["Grasslands"] + part["Shores"] + .6 * part["Highlands"])[..., None]
    straw = grass * np.clip(1 - rain / 900, 0, 1)[..., None] * .75
    b = b + (np.array([.72, .66, .34]) - b) * straw
    grown = (wood * cp.asnumpy(1 - part["Water"]))[..., None]
    b = b + (np.array([.13, .33, .12]) - b) * grown * .85
    white = np.where(line <= 0, 1, np.clip((p.z - line) / 250 + .5, 0, 1))[..., None] * ~sea[..., None]
    b = np.where(sea[..., None], b, b * shade); b = b + (np.array([.94, .96, .99]) - b) * white
    im = Image.new("RGB", (W, 2 * H + 150), (24, 26, 30)); g = ImageDraw.Draw(im)
    for n, (c, t) in enumerate(((a, "Rain, simulated"), (b, "What grows and what stays white"))):
        im.paste(Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)), (0, 44 + n * (H + 44))); g.text((14, 6 + n * (H + 44)), t, font=F(24), fill=(240, 240, 240))
        X, Y = (-74.56 + 180) / 360 * W, 90.1 / 180 * H + 44 + n * (H + 44); g.ellipse((X - 5, Y - 5, X + 5, Y + 5), outline=(255, 60, 60), width=2)
    x = 14
    for mm in (30, 100, 300, 1000, 3000):
        q = np.clip((np.log10(mm) - 1) / (np.log10(4000) - 1), 0, 1) * 4; i = min(int(q), 3); c = stops[i] + (stops[i + 1] - stops[i]) * (q - i)
        g.rectangle((x, 2 * H + 104, x + 22, 2 * H + 124), fill=tuple(int(v * 255) for v in c)); g.text((x + 30, 2 * H + 100), f"{mm} mm a year", font=F(18), fill=(230, 230, 230)); x += 190
    im.save(f"{P.OUT}/climate.png")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "kerbin"
    if what == "tune":
        tune()
    elif what == "earth":
        p = earth()
        rain, _ = p.rain()
        e, c, near = score(p, rain, True)
        print(f"Earth: typical error a factor {10 ** e:.2f}, rank agreement {c:.2f}, {near:.0%} of the places within a factor 2; land {float((rain * P.rows)[~p.sea].sum() / cp.broadcast_to(P.rows, rain.shape)[~p.sea].sum()):.0f} mm")
    else:
        p, part = kerbin()
        print(f"trade winds to {p.hadley:.0f} deg")
        rain, damp = p.rain()
        versus(p, part, rain, "wind, sea and mountains only")
        kept = held(rain, part)
        land, area = ~p.sea, cp.broadcast_to(P.rows, rain.shape)
        share = lambda m: float((area * m)[land].sum() / area[land].sum())
        dry = kept < rain * .8; wet = kept > rain * 1.25
        print(f"held inside stock's biomes: {share(~dry & ~wet):.0%} of the land unchanged, {share(wet):.0%} raised, {share(dry):.0%} lowered; land now {float((kept * area)[land].sum() / area[land].sum()):.0f} mm")
        r = cp.asnumpy(kept)
        line, (trees, thin) = snowline(p.lat, r), treeline(p.lat)
        line[cp.asnumpy(sum(part[n] for n in ("Ice Caps", "Northern Ice Shelf", "Southern Ice Shelf"))) > .5] = 0      # stock's ice is ice
        grow = woods(p.lat[:, None], p.z, r)
        l = cp.asarray(np.abs(p.lat))[:, None]
        white = cp.asarray((p.z > line) | (line <= 0))
        print(f"snow on {share(white):.0%} of the land, woods could cover {share(cp.asarray(grow)):.0%}; land between 45 and 70 deg: snow {float((area * white)[land & (l > 45) & (l < 70)].sum() / area[land & (l > 45) & (l < 70)].sum()):.0%}")
        print("  lat   snow line m: wettest tenth, driest tenth of the land   trees to m")
        for a in (0, 10, 20, 30, 40, 50, 60, 70, 76):
            j = np.abs(np.abs(p.lat) - a) < 2.5; q = line[j][cp.asnumpy(land)[j]]; i = np.argmin(np.abs(p.lat - a))
            print(f"  {a:3d}   {np.percentile(q, 10):6.0f} {np.percentile(q, 90):6.0f}   {trees[i]:6.0f} ({'thin air' if thin[i] else 'cold'})")
        j, i = int(90.1 / 180 * p.H), int((180 - 74.56) / 360 * p.W)
        print(f"space center: {r[j, i - 4]:.0f} mm a year, woods {grow[j, i - 4]:.2f}; the range west of it: {r[j, i - 28]:.0f} mm, snow from {line[j, i - 28]:.0f} m")
        np.savez_compressed(f"{P.OUT}/climate.npz", rain=r, simulated=cp.asnumpy(rain), damp=cp.asnumpy(damp), line=line, trees=np.broadcast_to(trees[:, None].astype(np.float32), r.shape), woods=grow.astype(np.float32), moist=moist(p.lat[:, None], p.z, r).astype(np.float32), z=p.z, sea=cp.asnumpy(p.sea))
        draw(p, part, r, grow, line)

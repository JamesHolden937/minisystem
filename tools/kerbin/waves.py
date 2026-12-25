#!/usr/bin/env python3
"""How high the waves are along every coast, in metres: from the simulated winds (climate.py) and the open water in front.

  .venv/bin/python tools/kerbin/waves.py          Kerbin -> logs/procKerbin/waves.npz (mean wave height, m, on the 9 km grid; 0 away from coasts)
  .venv/bin/python tools/kerbin/waves.py earth    the same on the real Earth against known mean wave heights off 30 coasts
From each shore point 36 rays run out over the sea until they meet land. Where the wind blows along a ray towards the shore the waves on it grow by the usual law (height squared = 2.56e-6 U2 F / g, U wind, F distance),
up to what that wind can hold; swell that is higher already runs on and loses half its energy in FADE km. The wind is the mean one plus gusts from every side: GUST in the tropics, more where storms run."""
import os
import sys

import cupy as cp
import numpy as np

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import climate as C
import planet as P

GUST, STORMY, FADE, CALM, LAST = 3.0, 12.0, 9000., 2.5, .34     # m/s, m/s, km, cap against a steady wind's, and the share left because no wind blows for ever. Set on Earth


def heights(p):
    p.grid()
    H, W = p.H, p.W
    U = V = 0
    for belt in p.seasons:
        u, v, _, _, west = p.winds(belt, C.KNOBS)
        U, V = U + u / len(p.seasons), V + v / len(p.seasons)
    gust = cp.asarray(np.repeat((GUST + (STORMY - GUST) * west ** .5)[:, None], W, 1), cp.float32)
    land = ~p.sea
    y, x, _ = (*cp.nonzero(land & P.edge(land)), 0)
    R = p.R / 1e3
    la, lo = cp.radians(cp.asarray(p.lat, cp.float32))[y], cp.radians((x + .5) / W * 360 - 180).astype(cp.float32)
    px = np.pi * R / H
    d = np.unique(np.round(np.geomspace(1.5 * px, min(6000, np.pi * R * .45), 60), 1)); w = np.gradient(d)           # km along the ray
    dirs = np.radians(np.arange(0, 360, 10.))
    out = cp.zeros(len(y), cp.float32)
    D, dd = cp.asarray(d / R, cp.float32)[None, None], cp.asarray(w * 1e3, cp.float32)[None, None]
    for i in range(0, len(y), 6000):
        s = slice(i, i + 6000)
        a0, o0, t = la[s][:, None, None], lo[s][:, None, None], cp.asarray(dirs, cp.float32)[None, :, None]
        a = cp.arcsin(cp.clip(cp.sin(a0) * cp.cos(D) + cp.cos(a0) * cp.sin(D) * cp.cos(t), -1, 1))
        o = o0 + cp.arctan2(cp.sin(t) * cp.sin(D) * cp.cos(a0), cp.cos(D) - cp.sin(a0) * cp.sin(a))
        j, k = cp.clip(((.5 - a / np.pi) * H).astype(cp.int32), 0, H - 1), ((o / (2 * np.pi) + .5) * W).astype(cp.int32) % W
        wet = cp.cumprod(p.sea[j, k], 2).astype(cp.float32)                                                          # open water all the way from the shore
        # direction back to the shore, seen from the point on the ray
        e, n = -cp.sin(o - o0) * cp.cos(a0), cp.cos(a) * cp.sin(a0) - cp.sin(a) * cp.cos(a0) * cp.cos(o - o0)
        q = cp.maximum(cp.hypot(e, n), 1e-6)
        m, g = (U[j, k] * e + V[j, k] * n) / q, gust[j, k]
        push = cp.exp(-.5 * (m / g) ** 2) * m * g / np.sqrt(2 * np.pi) + (m * m + g * g) * .5 * (1 + C_erf(m / (g * 2 ** .5)))      # mean of (wind towards the shore)^2 over the gusts
        lose = cp.exp(-dd / 1e3 / (FADE / np.log(2)))
        grow, most = 2.56e-6 / 9.81 * push * dd, (.24 / 9.81 * CALM * 2 * push) ** 2
        e2 = cp.zeros(push.shape[:2], cp.float32)                                                                    # Hs^2 of what comes along this ray, from its far end to the shore
        for k in range(len(d) - 1, -1, -1):
            e2 = e2 * lose[:, :, k]
            e2 = cp.where(e2 < most[:, :, k], cp.minimum(e2 + grow[:, :, k], most[:, :, k]), e2) * wet[:, :, k]
        out[s] = LAST * cp.sqrt(e2.mean(1) * 2)                                                                              # half the circle is land
    f = cp.zeros((H, W), cp.float32); f[y, x] = out
    return f


def C_erf(x):
    from cupyx.scipy.special import erf
    return erf(x)


# mean height of the waves off open coasts, m, from memory of wave atlases, rounded
KNOWN = """Ireland 53.5 -10 2.9;Norway 62 5 2.3;Portugal 40 -9 2.1;Oregon 44 -124 2.4;California 35 -121 2.0;Chile south -42 -74 2.9;Chile north -23 -70.5 1.9;Peru -10 -78.5 1.8;Namibia -24 14.5 1.9;South Africa -34 18.4 2.4
Durban -29 32 1.8;Perth -32 115.7 2.1;Tasmania -42.5 145.3 3.0;Sydney -33.5 151.5 1.6;New Zealand -42 171.2 2.3;Hawaii 19.8 -155.2 2.0;Florida east 28 -80.6 1.1;Carolina 35 -76 1.3;Texas 27.5 -97.3 .9;Venezuela 10.6 -66 1.2
Natal -5.5 -35.3 1.6;Senegal 15 -17 1.5;Ghana 5 -1.5 1.2;Israel 32 34.8 .9;Italy east 43 13.8 .6;Finland 60 22 .5;Persian Gulf 26 50.3 .5;Red Sea 21 39.2 .8;Sri Lanka 6.2 80.5 1.4;Vietnam 14 109 1.2;Japan 36 140.7 1.5;Korea west 36.5 126.4 .6
Hudson Bay 58 -93 .7;Java south -8 110 1.8;Black Sea 41.4 31.5 .8"""


def known(p, f):
    a, b, name = [], [], []
    y, x = (cp.asnumpy(v) for v in cp.nonzero(f))
    P3 = cp.asnumpy(P.vec(cp.asarray(p.lat, cp.float32)[y], cp.asarray((x + .5) / p.W * 360 - 180, cp.float32)))
    g = cp.asnumpy(f)
    for s in KNOWN.replace("\n", ";").split(";"):
        q = s.split(); la, lo, m = np.radians(float(q[-3])), np.radians(float(q[-2])), float(q[-1])
        c = P3 @ np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])
        i = np.argsort(-c)[:6]
        a.append(np.median(g[y[i], x[i]])); b.append(m); name.append(" ".join(q[:-3]))
    a, b = np.array(a), np.array(b)
    return a, b, name


if __name__ == "__main__":
    if sys.argv[1:] == ["earth"]:
        p = C.earth(); f = heights(p); a, b, name = known(p, f)
        print("  ".join(f"{n} {u:.1f} ({v})" for n, u, v in zip(name, a, b)))
        print(f"Earth: typical error {np.sqrt(((a - b) ** 2).mean()):.2f} m, correlation {np.corrcoef(a, b)[0, 1]:.2f}, mean {a.mean():.2f} against {b.mean():.2f}")
    else:
        p, part = C.kerbin(); f = heights(p); v = cp.asnumpy(f[f > 0])
        la = np.repeat(np.abs(p.lat)[:, None], p.W, 1)[cp.asnumpy(f) > 0]
        print("Kerbin's coasts, mean wave height m: " + "  ".join(f"{q} % under {np.percentile(v, q):.2f}" for q in (10, 25, 50, 75, 90)), f" highest {v.max():.2f}")
        print("  by latitude: " + "  ".join(f"{a}-{a + 15}: {np.median(v[(la >= a) & (la < a + 15)]):.2f}" for a in range(0, 75, 15)))
        np.savez_compressed(f"{P.OUT}/waves.npz", waves=cp.asnumpy(f))

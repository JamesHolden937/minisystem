#!/usr/bin/env python3
"""Fits Knobs::want (weather.h): how much cloudier each belt of 15 degrees is made so that the drawn cloud's mean density comes to TARGET.  fitLat.py [ROUNDS]  (about 15 s a round; build.sh first)
The density is worked out as in Weather.shader low(), with random numbers for the pattern. TARGET: Blackrack's map, with a third of its lack of cloud at the equator made up, since Earth has a rain belt there."""
import os, subprocess, sys, tempfile
import numpy as np
ROOT = os.path.realpath(os.path.dirname(os.path.abspath(__file__)) + "/../.."); TARGET = np.array([.24, .18, .31, .48, .58, .52]); la = np.abs(90 - (np.arange(256) + .5) / 256 * 180); rng = np.random.default_rng(1)
ramp = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(((x - a) / (b - a)).clip(0, 1)); bell = lambda r: (lambda q: np.log(q / (1 - q)) / 1.7)(r.clip(.012, .988))


def density(tone):
    s = bell(tone); s = np.where(s < -.35, -.35 + (s + .35) * (1 - .85 * .95), s); storm = ramp(s, -.3, .8); k = .5 + .38 * storm; much = 1.6 + (np.sqrt(1 - .88 ** 2) - 1.6) * storm
    z = k * s + much * bell(rng.random(s.shape)) - .27 * (1 - storm) * 1.6; return .95 * (1 - np.exp(-.45 * np.maximum(z + .75, 0) ** 1.7))


def run(want):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([f"{ROOT}/logs/weather/weather", "run", f"{ROOT}/logs/weather/in_512.bin", "3", "30", "1800", "43200", d + "/r.bin", "10", *[f"want{i}={v:.4f}" for i, v in enumerate(want)]], check=True, stdout=subprocess.DEVNULL)
        t = np.fromfile(d + "/r.bin", np.uint8).reshape(-1, 15, 256, 512)[:, 14]
    c = density((t + rng.random(t.shape)) / 256).mean((0, 2)); return np.array([np.average(c[(la >= x) & (la < x + 15)], weights=np.cos(np.radians(la[(la >= x) & (la < x + 15)]))) for x in range(0, 90, 15)])


if __name__ == "__main__":
    want = np.zeros(6)
    for n in range(int(sys.argv[1]) if len(sys.argv) > 1 else 5):
        got = run(want); print("want", want.round(3).tolist(), "gives", got.round(2).tolist(), "wanted", TARGET.tolist(), flush=True); want = want + .8 * (TARGET - got); want -= np.average(want, weights=[.259, .241, .207, .159, .1, .034])
    print("next", want.round(3).tolist())

#!/usr/bin/env python3
"""shot.py OUT NAME k=v .. : one AccumProbe.shot in the session's game; writes OUT/NAME.<i>.png"""
import os, sys, glob
import numpy as np
from PIL import Image
H = os.path.expanduser("~"); os.environ["LIGHTLAB_KSP"] = H + "/KSP-RT"; sys.path.insert(0, H + "/minisystem/tools/lighting"); import lightLab as L
def shot(out, name, **a):
    f = os.path.abspath(out) + "/" + name; said = L.call("AccumProbe.shot", file=f, **a); w, h = map(int, said.split()[:2])
    for i in range(int(a.get("n", 1))):
        Image.fromarray(np.fromfile(f"{f}.{i}", np.uint8).reshape(h, w, 3)[::-1]).save(f"{f}.{i}.png"); os.remove(f"{f}.{i}")
    return said
if __name__ == "__main__": print(shot(sys.argv[1], sys.argv[2], **dict(x.split("=", 1) for x in sys.argv[3:])))

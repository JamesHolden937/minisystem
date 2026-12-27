"""Shared by closeup.py and mist.py."""
import cupy as cp
import cupyx.scipy.ndimage as gpu
import numpy as np

SIZE, FULL = 900, 16384                                  # pixels a side; the maps' width


class nd:                                                # scipy's filters are not installed: the GPU's, for plain arrays
    gaussian_filter = staticmethod(lambda a, s, **k: cp.asnumpy(gpu.gaussian_filter(cp.asarray(a), s, **k)))
    map_coordinates = staticmethod(lambda a, at, **k: cp.asnumpy(gpu.map_coordinates(cp.asarray(a), cp.stack([cp.asarray(q, cp.float32) for q in at]), **k)))
    minimum_filter = staticmethod(lambda a, s: cp.asnumpy(gpu.minimum_filter(cp.asarray(a), s)))
    shift = staticmethod(lambda a, d, **k: cp.asnumpy(gpu.shift(cp.asarray(a), d, **k)))


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

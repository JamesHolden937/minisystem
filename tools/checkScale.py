#!/usr/bin/env python3
"""Size check: power-weighted mean wavenumber (cycles round the equator) of a generated map at SIZE x, against the stock map.
Ratio 1 = structures the same size in metres.  Usage: checkScale.py name [name ...]  (names from cloudMaps.MAPS)"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
import procClouds as P
from cloudMaps import MAPS
for n in sys.argv[1:] or MAPS:
    mp = MAPS[n]
    a = P.load_gray(mp['src'])
    f = os.path.join(P.DIR, n + ('.dds' if mp['kind'] not in ('png', 'wxpng') else '.png'))
    if not os.path.exists(f): continue
    b = Image.open(f); b.load(); b = np.array(b.convert('L') if mp['kind'] not in ('png', 'wxpng') else b.convert('RGBA').getchannel('A' if False else 0), np.float32)
    nb = int(np.log2(a.shape[1] // 2))
    st = lambda x: x[int(x.shape[0] * (0.5 - P.BAND / np.pi)):int(x.shape[0] * (0.5 + P.BAND / np.pi))]
    ta = P.band_power(st(a), nb)
    sb = st(b); w = b.shape[1]; s = sb - sb.mean(); Pw = (np.abs(np.fft.rfft(s * np.hanning(w), axis=1)) ** 2).mean(0); Pw[0] = 0
    tb = np.array([Pw[int(round(P.SIZE * 2 ** k)):int(round(P.SIZE * 2 ** (k + 1)))].sum() for k in range(nb)]); tb /= tb.sum()
    ks = np.array([1.5 * 2 ** k for k in range(nb)])
    print('%-24s ratio %.2f   (stock mean n %.0f, generated %.0f)' % (n, (tb * ks).sum() / (ta * ks).sum(), (ta * ks).sum(), (tb * ks).sum() ))

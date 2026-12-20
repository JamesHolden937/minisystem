#!/usr/bin/env python3
"""Retile Eve's cloud maps for the x2.5 system (SIZE).

EVE samples coverage/type maps in lon/lat over the whole sphere, so at x2.5 every structure is 2.5x wider
than stock (the metre-based noise stays the same). Each map is repeated SIZE times in longitude (one
crossfaded seam) and mirror-tiled SIZE times in latitude (continuous), poles faded to the row mean, so
structures keep their stock size in metres. Writes GameData/MiniSystem/PluginData/EveTiled/* and
MiniSystemClouds.cfg (re-points TPREve-* layers). Reads the live game's GameData (GAME env, default
~/KSP-Retooled/GameData). Geographic maps (Eve_Ocean) and the flow map are left alone.
"""
import os, re, struct, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from config import SIZE

GAME = os.environ.get('GAME', os.path.expanduser('~/KSP-Retooled/GameData'))
OUT = os.path.join(os.path.dirname(__file__), '..', 'GameData', 'MiniSystem')
TILED = os.path.join(OUT, 'PluginData', 'EveTiled')
SEAM = 0.08      # fraction of the longitude circle used for the crossfade
CROP = 0.045     # source rows at each pole dropped before tiling (stock maps hold a smeared pole band)
POLE = 0.03      # fraction of the height faded to the row mean at each pole
PD = 'StockVolumetricClouds/Clouds/Textures/PluginData/Eve/'

# (source relative to GAME, output name, output (w, h), kind), kind: bc4 (R channel dds) or png (all channels)
MAPS = [
    (PD + 'EveCoverage.dds', 'EveCoverage', (10240, 5120), 'bc4'),
    (PD + 'PerlinPillars.dds', 'PerlinPillars', (10240, 5120), 'bc4'),
    ('SPVE/PluginData/Noise.dds', 'Noise', (2560, 1280), 'bc4'),
    ('SPVE/PluginData/Noise2.dds', 'Noise2', (2560, 1280), 'bc4'),
    ('TPR/PluginData/Eve_Clouds1.png', 'Eve_Clouds1', (4096, 2048), 'png'),
    ('TPR/PluginData/Eve_Clouds2.png', 'Eve_Clouds2', (4096, 2048), 'png'),
    ('TPR/PluginData/Eve_Clouds2C.png', 'Eve_Clouds2C', (6144, 3072), 'png'),
]


def bilin(a, x, axis):
    """Linear sample of a along axis at float indices x (wrapped for axis 1, clamped for axis 0)."""
    n = a.shape[axis]
    x0 = np.floor(x).astype(np.int64)
    f = (x - x0).astype(np.float32)
    i0 = x0 % n if axis == 1 else np.clip(x0, 0, n - 1)
    i1 = (x0 + 1) % n if axis == 1 else np.clip(x0 + 1, 0, n - 1)
    if axis == 0:
        return a[i0] * (1 - f)[:, None] + a[i1] * f[:, None]
    return a[:, i0] * (1 - f)[None, :] + a[:, i1] * f[None, :]


def retile(src, w, h):
    """src: float32 (H, W) in 0..255 -> (h, w)."""
    sh, sw = src.shape
    v = (np.arange(h) + 0.5) / h
    t = (SIZE * v) % 2.0
    t = 1 - np.abs(1 - t)                      # triangle wave: mirror tiling in latitude
    r = bilin(src, (CROP + t * (1 - 2 * CROP)) * sh - 0.5, 0)            # (h, sw)
    # poles: fade to the row mean
    pw = np.clip(np.minimum(v, 1 - v) / POLE, 0, 1)
    pw = (pw * pw * (3 - 2 * pw))[:, None]
    rm = r.mean(1, keepdims=True)
    r = rm + (r - rm) * pw
    u = (np.arange(w) + 0.5) / w
    xa = (SIZE * u) % 1.0 * sw - 0.5
    xc = (SIZE * (u - 1.0)) % 1.0 * sw - 0.5   # continues from u = 0, so u = 1 matches u = 0
    s = np.clip((u - (1 - SEAM)) / SEAM, 0, 1)
    s = s * s * (3 - 2 * s)
    a = bilin(r, xa, 1)
    c = bilin(r, xc, 1)
    m = r.mean()
    k = np.sqrt((1 - s) ** 2 + s ** 2).astype(np.float32)   # keep contrast through the crossfade
    out = m + ((a * (1 - s) + c * s) - m) / k
    return np.clip(out, 0, 255)


def bc4(img):
    """float (H, W) 0..255 -> BC4 blocks bytes (unsigned, 8-value mode)."""
    h, w = img.shape
    b = np.rint(img).astype(np.uint8).reshape(h // 4, 4, w // 4, 4).transpose(0, 2, 1, 3).reshape(-1, 16)
    a0 = b.max(1).astype(np.int32)
    a1 = b.min(1).astype(np.int32)
    k = np.arange(8)
    pal = np.empty((len(b), 8), np.float32)
    pal[:, 0] = a0
    pal[:, 1] = a1
    for i in range(1, 7):
        pal[:, 1 + i] = ((7 - i) * a0 + i * a1) / 7.0
    idx = np.empty((len(b), 16), np.uint8)
    for j in range(16):
        idx[:, j] = np.abs(b[:, j:j + 1].astype(np.float32) - pal).argmin(1)
    bits = np.zeros(len(b), np.uint64)
    for j in range(16):
        bits |= idx[:, j].astype(np.uint64) << np.uint64(3 * j)
    out = np.empty((len(b), 8), np.uint8)
    out[:, 0] = a0
    out[:, 1] = a1
    for j in range(6):
        out[:, 2 + j] = ((bits >> np.uint64(8 * j)) & np.uint64(255)).astype(np.uint8)
    return out.tobytes()


def write_dds(path, img):
    h, w = img.shape
    with open(os.path.join(GAME, 'SPVE/PluginData/Noise2.dds'), 'rb') as f:
        hdr = bytearray(f.read(128))               # a BC4U header, patched for the new size
    struct.pack_into('<I', hdr, 12, h)
    struct.pack_into('<I', hdr, 16, w)
    struct.pack_into('<I', hdr, 20, w * h // 2)
    with open(path, 'wb') as f:
        f.write(hdr)
        f.write(bc4(img))


def main():
    os.makedirs(TILED, exist_ok=True)
    for srcp, name, (w, h), kind in MAPS:
        im = Image.open(os.path.join(GAME, srcp))
        im.load()
        if kind == 'bc4':
            a = np.array(im.convert('L'), np.float32)
            write_dds(os.path.join(TILED, name + '.dds'), retile(a, w, h))
        else:
            a = np.array(im.convert('RGBA'), np.float32)
            chans = [retile(a[:, :, c], w, h) for c in range(4)]
            Image.fromarray(np.stack(chans, -1).astype(np.uint8), 'RGBA').save(os.path.join(TILED, name + '.png'), optimize=False)
        print('wrote', name, flush=True)
    write_cfg()


def write_cfg():
    P = 'MiniSystem/PluginData/EveTiled/'
    layers = {  # layer -> {old value suffix: new name}
        'TPREve-clouds1': ['EveCoverage', 'PerlinPillars', 'Eve_Clouds1'],
        'TPREve-clouds1.5': ['EveCoverage', 'PerlinPillars', 'Eve_Clouds1'],
        'TPREve-clouds2': ['PerlinPillars', 'Eve_Clouds2', 'Eve_Clouds2C'],
        'TPREve-clouds2.5': ['Eve_Clouds2', 'Eve_Clouds2C'],
        'Eve-fog': ['Noise2'],
        'Eve-explodium-rain': ['Noise'],
    }
    lines = ['// generated by tools/tileEveClouds.py: Eve cloud maps retiled for the x%g system' % SIZE,
             '@EVE_CLOUDS:LAST[MiniSystem]', '{']
    for lay, maps in layers.items():
        lines += ['\t@OBJECT:HAS[#name[%s]]' % lay, '\t{']
        for m in maps:
            for path in (['settings', '_MainTex'], ['layerRaymarchedVolumeV5', 'coverageMap'], ['layerRaymarchedVolumeV5', 'cloudTypeMap']):
                ind = '\t\t'
                txt = ''
                for i, n in enumerate(path):
                    sel = '@%s' % n if i < len(path) - 1 else '@%s:HAS[#value[*/%s]]' % (n, m)
                    txt += ind + '\t' * i + sel + '\n' + ind + '\t' * i + '{\n'
                txt += ind + '\t' * len(path) + '@value = %s%s\n' % (P, m)
                for i in reversed(range(len(path))):
                    txt += ind + '\t' * i + '}\n'
                lines.append(txt.rstrip('\n'))
        lines += ['\t}']
    lines += ['}']
    open(os.path.join(OUT, 'MiniSystemClouds.cfg'), 'w').write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()

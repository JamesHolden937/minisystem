#!/usr/bin/env python3
"""Procedural replacement cloud maps for the x2.5 system (own textures, nothing of the mods' is copied into the repo).

EVE samples coverage/type maps in lon/lat over the whole sphere, so at x SIZE every structure is SIZE times wider than
stock. For each map listed in MAPS this synthesises a new one from 3D value noise sampled on the sphere (no seams, no
pole pinching) whose band spectrum around the equator matches the stock map at wavelengths SIZE times longer in
texels, i.e. the same size in metres; the stock value distribution (and, for colour maps, the stock value->colour
relation) is matched by quantile mapping. The stock map is only *read* (live GameData) to measure it.

  procClouds.py [Body ...]     writes GameData/MiniSystem/PluginData/Clouds/<name>.dds|png + MiniSystemClouds.cfg
Outputs are git-ignored (regenerate with this script).
"""
import os, struct, sys
import numpy as np
from multiprocessing import Pool
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

sys.path.insert(0, os.path.dirname(__file__))
from config import SIZE

GAME = os.environ.get('GAME', os.path.expanduser('~/KSP-Retooled/GameData'))
OUT = os.path.join(os.path.dirname(__file__), '..', 'GameData', 'MiniSystem')
DIR = os.path.join(OUT, 'PluginData', 'Clouds')
BAND = np.radians(8)        # equatorial strip used to measure / calibrate spectra
SEED = 7


def hash3(ix, iy, iz, seed):
    h = (ix.astype(np.uint32) * np.uint32(73856093)) ^ (iy.astype(np.uint32) * np.uint32(19349663)) ^ \
        (iz.astype(np.uint32) * np.uint32(83492791)) ^ np.uint32(seed * 2654435761 % 2**32)
    h ^= h >> np.uint32(16); h *= np.uint32(0x7feb352d); h ^= h >> np.uint32(15); h *= np.uint32(0x846ca68b); h ^= h >> np.uint32(16)
    return h.astype(np.float32) * np.float32(2.0 / 4294967295.0) - np.float32(1.0)


def vnoise(p, seed):
    """3D value noise at points p (3, ...) in lattice units, range about -1..1."""
    i = np.floor(p).astype(np.int64)
    f = (p - i).astype(np.float32)
    s = f * f * f * (f * (f * 6 - 15) + 10)
    out = 0
    for dx in (0, 1):
        wx = s[0] if dx else 1 - s[0]
        for dy in (0, 1):
            wy = s[1] if dy else 1 - s[1]
            for dz in (0, 1):
                wz = s[2] if dz else 1 - s[2]
                out = out + hash3(i[0] + dx, i[1] + dy, i[2] + dz, seed) * (wx * wy * wz)
    return out


def sphere_pts(rows, w, h):
    v = (np.asarray(rows)[:, None] + 0.5) / h
    u = (np.arange(w)[None, :] + 0.5) / w
    lat = (0.5 - v) * np.pi
    lon = u * 2 * np.pi
    c = np.cos(lat)
    sh = (len(v), u.shape[1])
    return np.stack([np.broadcast_to(c * np.cos(lon), sh), np.broadcast_to(np.sin(lat), sh), np.broadcast_to(c * np.sin(lon), sh)])


def octave_cells(k):
    """Lattice cells per unit radius for octave k, whose band is n' = SIZE*[2^k, 2^(k+1)) cycles round the equator."""
    return SIZE * 1.5 * 1.7 * 2.0 ** k / (2 * np.pi)


def field_rows(args):
    rows, w, h, amps, seed = args
    p = sphere_pts(rows, w, h)
    out = 0
    for k, a in enumerate(amps):
        if a > 0:
            out = out + a * vnoise(p * octave_cells(k) + 17.3 * k, seed + k)
    if isinstance(out, int):
        out = np.zeros((len(rows), w))
    return out.astype(np.float32)


def field(pool, w, h, amps, rows=None, seed=SEED):
    rows = np.arange(h) if rows is None else rows
    chunks = [(rows[i:i + 32], w, h, amps, seed) for i in range(0, len(rows), 32)]
    return np.concatenate(pool.map(field_rows, chunks), 0)


def band_power(strip, nbins):
    """strip (rows, W) -> fraction of variance per stock-octave band (bins of cycles round the equator)."""
    s = strip - strip.mean()
    win = np.hanning(s.shape[1]).astype(np.float32)
    P = (np.abs(np.fft.rfft(s * win, axis=1)) ** 2).mean(0)
    P[0] = 0
    res = []
    for k in range(nbins):
        res.append(P[2 ** k:2 ** (k + 1)].sum())
    res = np.array(res)
    return res / max(res.sum(), 1e-30)


def calibrate(pool, stock, w, h, seed):
    """Octave amplitudes so the new field's band power (at SIZE x the wavenumbers) matches the stock map's."""
    sh, sw = stock.shape
    r0 = int(sh * (0.5 - BAND / np.pi)); r1 = int(sh * (0.5 + BAND / np.pi))
    nb = int(np.log2(sw // 2))
    target = band_power(stock[r0:r1], nb)
    if not np.isfinite(target).all() or target.sum() <= 0:
        target = np.array([2.0 ** (-0.5 * k) for k in range(nb)]); target /= target.sum()   # nearly empty map: generic spectrum
    rows = np.arange(int(h * (0.5 - BAND / np.pi)), int(h * (0.5 + BAND / np.pi)))
    amps = np.sqrt(target)
    for it in range(10):
        f = field(pool, w, h, amps, rows, seed)
        # measured band power in the new map's own wavenumbers (SIZE x stock bins, rounded to the nearest index)
        s = f - f.mean()
        win = np.hanning(w).astype(np.float32)
        P = (np.abs(np.fft.rfft(s * win, axis=1)) ** 2).mean(0); P[0] = 0
        m = np.array([P[int(round(SIZE * 2 ** k)):int(round(SIZE * 2 ** (k + 1)))].sum() for k in range(nb)])
        m = m / m.sum()
        amps = amps * np.clip(np.sqrt(target / np.maximum(m, 1e-12)), 0.3, 3.0) ** 0.8
        amps = amps / np.sqrt((amps ** 2).sum())
    return amps, target, m


def quantile_map(f, ref, nbins=4096):
    """Monotone map of f onto the distribution of ref (flat arrays)."""
    qs = np.linspace(0, 1, nbins)
    fs = np.quantile(f[::7, ::7], qs)
    rs = np.quantile(ref, qs)
    return np.interp(f, fs, rs).astype(np.float32)


def bc4(img):
    h, w = img.shape
    b = np.rint(np.clip(img, 0, 255)).astype(np.uint8).reshape(h // 4, 4, w // 4, 4).transpose(0, 2, 1, 3).reshape(-1, 16)
    a0 = b.max(1).astype(np.int32); a1 = b.min(1).astype(np.int32)
    pal = np.empty((len(b), 8), np.float32)
    pal[:, 0] = a0; pal[:, 1] = a1
    for i in range(1, 7):
        pal[:, 1 + i] = ((7 - i) * a0 + i * a1) / 7.0
    bits = np.zeros(len(b), np.uint64)
    for j in range(16):
        idx = np.abs(b[:, j:j + 1].astype(np.float32) - pal).argmin(1).astype(np.uint64)
        bits |= idx << np.uint64(3 * j)
    out = np.empty((len(b), 8), np.uint8)
    out[:, 0] = a0; out[:, 1] = a1
    for j in range(6):
        out[:, 2 + j] = ((bits >> np.uint64(8 * j)) & np.uint64(255)).astype(np.uint8)
    return out.tobytes()


def write_dds(path, img):
    h, w = img.shape
    hdr = bytearray(128)
    hdr[0:4] = b'DDS '
    struct.pack_into('<7I', hdr, 4, 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x80000, h, w, w * h // 2, 0, 1)
    struct.pack_into('<2I4s', hdr, 76, 32, 0x4, b'BC4U')
    struct.pack_into('<I', hdr, 108, 0x1000)
    with open(path, 'wb') as f:
        f.write(hdr); f.write(bc4(img))


def load_gray(path, rgba=False):
    im = Image.open(os.path.join(GAME, path)); im.load()
    return np.array(im.convert('RGBA') if rgba else im.convert('L'), np.float32)


STRUCT = {}


def body_of(name):
    for b in ('Kerbin', 'Laythe', 'Duna', 'Eve', 'Jool'):
        if name.startswith(b):
            return b


def weather_field(pool, body, kind, key, w, h, seed):
    """Structure (cyclones, fronts, zonal bands; procWeather) upsampled to w x h + calibrated fine detail, as one field."""
    import procWeather as W
    zs = lambda a: np.clip((a - np.median(a)) / (1.4826 * np.median(np.abs(a - np.median(a))) + 1e-9), -3, 3)
    if body not in STRUCT:
        STRUCT[body] = W.structure2(4096, 2048, key, seed=SEED + sum(map(ord, body)), T=1.7)
    st = STRUCT[body]
    H, H2, SP = zs(st['c']), zs(st['c2']), zs(st['speed'])
    Z, F, SH = zs(st['vort']), zs(st['conv']), zs(st['shear'])
    if kind in ('wx_cov', 'wxpng'):          # low / base cloud: moist air, helped by lifting
        g = 0.8 * H + 0.4 * F + 0.3 * Z
    elif kind == 'wx_type':                  # cloud type index rises with convection
        g = 0.4 * H + 0.7 * F + 0.6 * Z
    elif kind == 'wx_top':                   # convective tops: moist and lifted
        g = H + 1.0 * F + 0.9 * Z
    elif kind == 'wx_storm':                 # rain / dust storms along fronts and in cyclones
        g = 0.6 * H + 1.0 * F + 0.8 * Z + 0.4 * H2
    elif kind == 'wx_cirrus':                # upper cloud streaks along jet shear
        g = 0.8 * SH + 0.5 * H2 + 0.3 * H
    else:                                    # wx_fog: calm, humid
        g = 0.6 * H - 0.6 * SP + 0.3 * H2
    g = (g - g.mean()) / g.std()
    pad = 16                                   # wrap in longitude so the seam interpolates like any other column pair
    gp = np.concatenate([g[:, -pad:], g, g[:, :pad]], 1).astype(np.float32)
    pw = int(round(w * gp.shape[1] / g.shape[1]))
    up = np.array(Image.fromarray(gp, 'F').resize((pw, h), Image.BILINEAR))
    o = int(round((pw - w) / 2)); up = up[:, o:o + w]
    # fine detail: add per-octave noise so each band of the final field carries the stock map's share of the variance
    # (bands are cycles round the equator at SIZE x the stock wavenumbers); the flow supplies the large scales
    sh, sw = key.shape
    r0 = int(sh * (0.5 - BAND / np.pi)); r1 = int(sh * (0.5 + BAND / np.pi)); nb = int(np.log2(sw // 2))
    t = band_power(key[r0:r1], nb)
    if not np.isfinite(t).all() or t.sum() <= 0:
        t = np.array([2.0 ** (-0.5 * k) for k in range(nb)]); t /= t.sum()
    rows = np.arange(int(h * (0.5 - BAND / np.pi)), int(h * (0.5 + BAND / np.pi)))
    win = np.hanning(w).astype(np.float32)

    def bands(strip):
        sp = strip - strip.mean()
        Pw = (np.abs(np.fft.rfft(sp * win, axis=1)) ** 2).mean(0); Pw[0] = 0
        return np.array([Pw[int(round(SIZE * 2 ** k)):int(round(SIZE * 2 ** (k + 1)))].sum() for k in range(nb)])
    Ps = bands(up[rows[0]:rows[-1] + 1])
    K = 4                                                   # bands up to n ~ 2^K stock cycles come from the flow
    Vf = Ps[:K].sum() / max(t[:K].sum(), 1e-9)
    need = np.maximum(t * Vf - Ps, 0); need[:K] = 0
    # response of each noise octave in each band (unit amplitude), then non-negative solve for the octave powers
    M = np.zeros((nb, nb))
    for k in range(nb):
        a = np.zeros(nb); a[k] = 1.0
        M[:, k] = bands(field(pool, w, h, a, rows, seed))
    x = np.full(nb, 1e-3)
    for _ in range(400):                                    # multiplicative non-negative least squares
        x *= (M.T @ need + 1e-12) / (M.T @ (M @ x) + 1e-12)
    d = field(pool, w, h, np.sqrt(x), seed=seed)
    print('  detail: struct share %s | need %s' % (np.round(Ps / (t * Vf + 1e-12), 2), np.round(need / (t * Vf + 1e-12), 2)), flush=True)
    return up + d * (0.8 + 0.2 * np.clip(up, -1, 1))


def make(pool, name, src, size, kind):
    """src: path in GAME. kind 'bc4' (R channel) or 'png' (RGBA, colour from luminance quantiles)."""
    w, h = size
    seed = SEED + 101 * (sum(map(ord, name)) % 997)
    a = load_gray(src, kind in ('png', 'wxpng'))
    if a.shape[1] * SIZE > w:       # stock map finer than the output can show: measure it at the output's resolution
        nw = int(w / SIZE); nh = nw // 2
        a = np.stack([np.array(Image.fromarray(a[..., c] if a.ndim == 3 else a).resize((nw, nh), Image.BOX)) for c in range(a.shape[-1] if a.ndim == 3 else 1)], -1)
        a = a[..., 0] if a.shape[-1] == 1 else a
    if a.ndim == 2:
        key = a
    else:                            # colour maps: key on luminance, or on alpha when that carries the pattern
        key = a[..., 0] * .3 + a[..., 1] * .59 + a[..., 2] * .11
        if a.shape[-1] == 4 and a[..., 3].std() > key.std():
            key = a[..., 3]
    if kind.startswith('wx'):
        f = weather_field(pool, body_of(name), kind, key, w, h, seed)
    else:
        amps, target, m = calibrate(pool, key, w, h, seed)
        print('  %s amps %s\n   target %s\n   got    %s' % (name, np.round(amps, 2), np.round(target, 3), np.round(m, 3)), flush=True)
        f = field(pool, w, h, amps, seed=seed)
    if kind in ('bc4', 'wx_cov', 'wx_type', 'wx_top', 'wx_cirrus', 'wx_storm', 'wx_fog'):
        write_dds(os.path.join(DIR, name + '.dds'), quantile_map(f, key.ravel()))
    else:
        # colour = mean stock RGBA per luminance quantile
        order = np.argsort(key.ravel())
        q = 1024
        lut = np.stack([np.array([x.mean() for x in np.array_split(a[..., c].ravel()[order], q)]) for c in range(4)], -1)
        fs = np.quantile(f[::7, ::7], np.linspace(0, 1, 4097))
        t = np.clip(np.searchsorted(fs, f) / 4096.0, 0, 1) * (q - 1)
        i0 = np.floor(t).astype(int); fr = (t - i0)[..., None]
        img = lut[i0] * (1 - fr) + lut[np.minimum(i0 + 1, q - 1)] * fr
        Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGBA').save(os.path.join(DIR, name + '.png'))
    print('wrote', name, flush=True)


if __name__ == '__main__':
    from cloudMaps import MAPS, write_cfg
    want = sys.argv[1:]
    os.makedirs(DIR, exist_ok=True)
    with Pool(16) as pool:
        for name, m in MAPS.items():
            if want and not (set(want) & set(m['bodies'])) and name not in want:
                continue
            if not os.environ.get('FORCE') and any(os.path.exists(os.path.join(DIR, name + e)) for e in ('.dds', '.png')):
                continue
            make(pool, name, m['src'], m['size'], m['kind'])
    write_cfg(want)

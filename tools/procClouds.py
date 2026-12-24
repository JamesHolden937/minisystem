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
import cupy as cp
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

sys.path.insert(0, os.path.dirname(__file__))
from config import SIZE
import gpuKernels as G

GAME = os.environ.get('GAME', os.path.expanduser('~/KSP-Retooled/GameData'))
OUT = os.path.join(os.path.dirname(__file__), '..', 'GameData', 'MiniSystem')
DIR = os.path.join(OUT, 'PluginData', 'Clouds')
BAND = np.radians(8)        # equatorial strip used to measure / calibrate spectra
SEED = 7
CELLS = SIZE * 1.5 * 1.7 / (2 * np.pi)       # lattice cells per unit radius of octave 0 (x2 per octave); 1.7 calibrated


def field(w, h, amps, rows=None, seed=SEED, mode=0):
    """Octave sum (cupy float32) over the given rows of a w x h map; amps[k] > 0 are the octave amplitudes.
    mode 0 value noise (grain), 1 cellular bubbles (cumulus-like round puffs)."""
    return G.fbm_tex(w, h, amps, CELLS, seed, rows, mode)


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


def strip_power(strip, w, nb, win):
    """Variance per band (cycles round the equator at SIZE x the stock octaves) of a cupy strip (rows, w)."""
    sp = strip - strip.mean()
    Pw = (cp.abs(cp.fft.rfft(sp * win, axis=1)) ** 2).mean(0).get(); Pw[0] = 0
    return np.array([Pw[int(round(SIZE * 2 ** k)):int(round(SIZE * 2 ** (k + 1)))].sum() for k in range(nb)])


def stock_target(key, nb):
    sh, sw = key.shape
    t = band_power(key[int(sh * (0.5 - BAND / np.pi)):int(sh * (0.5 + BAND / np.pi))], nb)
    if not np.isfinite(t).all() or t.sum() <= 0:
        t = np.array([2.0 ** (-0.5 * k) for k in range(nb)]); t /= t.sum()      # nearly empty map: generic spectrum
    return t


def strip_rows(h):
    return np.arange(int(h * (0.5 - BAND / np.pi)), int(h * (0.5 + BAND / np.pi)))


def calibrate(stock, w, h, seed):
    """Octave amplitudes so the new field's band power (at SIZE x the wavenumbers) matches the stock map's."""
    nb = int(np.log2(stock.shape[1] // 2))
    target = stock_target(stock, nb)
    rows = strip_rows(h); win = cp.asarray(np.hanning(w).astype(np.float32))
    amps = np.sqrt(target)
    for it in range(10):
        m = strip_power(field(w, h, amps, rows, seed), w, nb, win)
        m = m / m.sum()
        amps = amps * np.clip(np.sqrt(target / np.maximum(m, 1e-12)), 0.3, 3.0) ** 0.8
        amps = amps / np.sqrt((amps ** 2).sum())
    return amps, target, m


def ref_quantiles(ref, nbins=4096):
    return cp.asarray(np.quantile(ref, np.linspace(0, 1, nbins)).astype(np.float32))


def quantile_map(f, ref, nbins=4096):
    """Monotone map of cupy f onto the distribution of ref (numpy array, or precomputed ref_quantiles); returns cupy float32."""
    qs = np.linspace(0, 1, nbins)
    fs = cp.quantile(f[::7, ::7].ravel(), cp.asarray(qs))
    rs = ref if isinstance(ref, cp.ndarray) else ref_quantiles(ref, nbins)
    return cp.interp(f.ravel(), fs, rs).astype(cp.float32).reshape(f.shape)


class ZonalRef:
    """Latitude-dependent quantile map onto a stock map: in each latitude band the value distribution becomes the stock's
    in that band (so the zonal climatology -- tropics vs poles -- is the stock's); maps are blended linearly in latitude."""
    NQ = 512

    def __init__(self, key, nbands=48):
        self.nb = nbands
        sh = key.shape[0]
        qs = np.linspace(0, 1, self.NQ)
        self.rs = []
        for j in range(nbands):
            r0 = int(max(0, (j - 0.5) / nbands * sh)); r1 = int(min(sh, (j + 1.5) / nbands * sh))
            self.rs.append(cp.asarray(np.quantile(key[r0:r1:2, ::3], qs).astype(np.float32)))
        self.qs = cp.asarray(qs)

    def __call__(self, f):
        h, w = f.shape
        out = cp.empty_like(f)
        fs = []
        for j in range(self.nb):
            r0 = int(max(0, (j - 0.5) / self.nb * h)); r1 = int(min(h, (j + 1.5) / self.nb * h))
            fs.append(cp.quantile(f[r0:r1:2, ::7].ravel(), self.qs))
        pos = ((cp.arange(h, dtype=cp.float32) + 0.5) / h * self.nb - 0.5)
        j0 = cp.clip(cp.floor(pos), 0, self.nb - 1).astype(cp.int32).get(); t = cp.clip(pos - cp.floor(pos), 0, 1).get()
        for j in range(self.nb):
            rows = np.nonzero(j0 == j)[0]
            if len(rows) == 0:
                continue
            a, b = rows[0], rows[-1] + 1
            jb = min(j + 1, self.nb - 1)
            blk = f[a:b].ravel()
            ya = cp.interp(blk, fs[j], self.rs[j]).reshape(b - a, w)
            yb = cp.interp(blk, fs[jb], self.rs[jb]).reshape(b - a, w)
            tt = cp.asarray(t[a:b].astype(np.float32))[:, None]
            out[a:b] = ya * (1 - tt) + yb * tt
        return out


def write_dds(path, img):
    """img: cupy float (h, w) 0..255 -> BC4U DDS."""
    h, w = img.shape
    hdr = bytearray(128)
    hdr[0:4] = b'DDS '
    struct.pack_into('<7I', hdr, 4, 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x80000, h, w, w * h // 2, 0, 1)
    struct.pack_into('<2I4s', hdr, 76, 32, 0x4, b'BC4U')
    struct.pack_into('<I', hdr, 108, 0x1000)
    with open(path, 'wb') as fh:
        fh.write(hdr); fh.write(G.bc4(cp.rint(cp.clip(img, 0, 255)).astype(cp.uint8)))


def load_gray(path, rgba=False):
    im = Image.open(os.path.join(GAME, path)); im.load()
    return np.array(im.convert('RGBA') if rgba else im.convert('L'), np.float32)


STRUCT = {}
INTERMITTENCY = float(os.environ.get('INTERMITTENCY', 1.1))


# per-body painting (tuned to that body's stock map: blob-size shares and per-scale contrast, see notes/visuals.md)
PAINT_BODY = dict(Laythe=dict(deck0=0.63, deck1=0.75))
BLUR20 = dict(Kerbin=0.7, Laythe=0.3)
TOP_KM, TOP_W = (3.0, 12.0, 6.0), 0.7      # storm core type: smoothing, large-scale cut-off, narrowest core (km); weight of base cover (checkTowers.py)
TYPE_KM = dict(Kerbin=4.0)                   # base type: tall cloud narrower than this (km) is cut down; bodies not named keep every peak
R_STOCK = dict(Kerbin=600000.0, Laythe=500000.0, Duna=320000.0, Eve=700000.0, Jool=6000000.0)   # stock radii, m


def body_of(name):
    for b in ('Kerbin', 'Laythe', 'Duna', 'Eve', 'Jool'):
        if name.startswith(b):
            return b


CASCADE_T = (0.55, 0.25, 0.10)      # flow back-tracing time for the cell-field, cell and puff levels
QC = {}


def cascade_field(body, kind, key, w, h, seed, **kw):
    """Scale-nested weather texture (cloudCascade): the flow latent as the coarsest level, cells / puffs / fray conditional on it."""
    import cloudCascade as CC
    g = weather_field(body, kind, key, w, h, seed, latent_only=True)
    st = STRUCT[body]
    if body not in QC:
        QC[body] = [G.trace(st['V'], 2048, 1024, T, 48, 0.0, 1).reshape(3, 1024, 2048) for T in CASCADE_T]
    out = CC.run(g, *QC[body], seed, **kw)
    return out


PAINT = {}


def paint_field(body, key, w, h):
    """Painted fields (cloudPaint) for a body at w x h, shared by its coverage / type / top maps so their textures line up."""
    import cloudPaint as CP
    k = (body, w, h)
    if k not in PAINT:
        PAINT.clear(); cp.get_default_memory_pool().free_all_blocks()
        from cloudMaps import MAPS
        if body + 'BaseCoverage' in MAPS:       # same latent whichever map asks first
            key = load_gray(MAPS[body + 'BaseCoverage']['src'])
        up = weather_field(body, 'wx_cov', key, w, h, SEED, latent_only=True)
        st = STRUCT[body]
        if body not in QC:
            QC[body] = [G.trace(st['V'], 2048, 1024, T, 48, 0.0, 1).reshape(3, 1024, 2048) for T in CASCADE_T]
        PAINT[k] = CP.run(up, QC[body][0], QC[body][1], SEED + sum(map(ord, body)), **CP.body_kw(R_STOCK[body]), **PAINT_BODY.get(body, {}))
        del up
    return PAINT[k]


def cascade_map(body, kind, key, w, h, seed, name=''):
    """Ordering field (cupy, to be quantile-mapped by ZonalRef) for the coverage / type / top kinds, from the painted fields."""
    out = paint_field(body, key, w, h)
    if kind == 'wx_top':
        return out[3].copy()
    if kind == 'wx_cell':                     # isolated storm cells (coverage and type alike)
        return out[5 if 'Weather2' in name else 4].copy()
    z = lambda a: (a - a.mean()) / a.std()
    from cupyx.scipy.ndimage import gaussian_filter1d, grey_opening
    px_km = 2 * np.pi * R_STOCK[body] / 1000.0 * SIZE / w
    def blur(a, km):
        s = km / px_km
        return gaussian_filter1d(gaussian_filter1d(a, s, axis=1, mode='wrap'), s, axis=0, mode='reflect')
    def opening(a, km):                       # removes peaks narrower than km
        r = km / 2 / px_km; n = int(r); y, x = np.mgrid[-n:n + 1, -n:n + 1]
        return grey_opening(a, footprint=cp.asarray(x * x + y * y <= r * r), mode='wrap')
    if kind == 'wx_type':
        if 'Top' in name:
            # storm core type: storm intensity plus the 3-12 km clusters of the base cover. Its puff-scale texture must not get
            # in: every puff became a 1.4 km wide, 10 km high spike (stock cores: ~10 km wide). The opening drops peaks under 6 km.
            f = z(blur(out[3], TOP_KM[0])) + TOP_W * z(blur(out[0], TOP_KM[0]) - blur(out[0], TOP_KM[1]))
            return blur(opening(f, TOP_KM[2]), 1.0)
        f = out[1] + 0.3 * (out[2] - 0.5) + 0.06 * out[0]      # 0.18 made every puff a tower (in-cloud type 2x stock)
        if body in TYPE_KM:                   # stock's tall low clouds are broad masses, never thin columns on lone puffs
            f = cp.minimum(f, blur(opening(f, TYPE_KM[body]), 0.7) + 0.1 * f.std())
        return f
    # base cover + its 4 km and 20 km blurs: neighbouring puffs join into clusters and clear sky into coherent areas,
    # instead of isolated puffs on black (stock blob-size shares of cloud and of clear sky)
    return out[0] + blur(out[0], 4.0) + BLUR20.get(body, 0.7) * blur(out[0], 20.0)


def weather_field(body, kind, key, w, h, seed, latent_only=False, name=''):
    """Flow structure (procWeather) resized to w x h + calibrated fine detail, as one field (cupy)."""
    if not latent_only and kind in ('wx_cov', 'wxpng', 'wx_top', 'wx_type', 'wx_cell') and os.environ.get('CASCADE', '1') != '0':
        return cascade_map(body, kind, key, w, h, seed, name)
    import procWeather as W
    zs = lambda a: cp.clip((a - cp.median(a)) / (1.4826 * cp.median(cp.abs(a - cp.median(a))) + 1e-9), -3, 3)
    if body not in STRUCT:
        _st, _V = W.structure2(4096, 2048, key, seed=SEED + sum(map(ord, body)))
        STRUCT[body] = {k: zs(v) for k, v in _st.items()}; STRUCT[body]['V'] = _V
    st = STRUCT[body]
    H, H2, SP, Z, F, SH = (st[k] for k in ('c', 'c2', 'speed', 'vort', 'conv', 'shear'))
    if kind in ('wx_cov', 'wxpng'):          # low / base cloud: moist air, helped by lifting
        g = 0.8 * H + 0.4 * F + 0.3 * Z
    elif kind == 'wx_type':                  # cloud type index rises with convection
        g = 0.15 * H + 0.5 * F + 0.4 * Z + 0.7 * H2
    elif kind == 'wx_top':                   # convective tops: moist and lifted
        g = H + 1.0 * F + 0.9 * Z
    elif kind == 'wx_storm':                 # rain / dust storms along fronts and in cyclones
        g = 0.6 * H + 1.0 * F + 0.8 * Z + 0.4 * H2
    elif kind == 'wx_cirrus':                # upper cloud streaks along jet shear
        g = 0.8 * SH + 0.5 * H2 + 0.3 * H
    else:                                    # wx_fog: calm, humid
        g = 0.6 * H - 0.6 * SP + 0.3 * H2
    nb = int(np.log2(key.shape[1] // 2))
    t = stock_target(key, nb)
    nbar = (t * 1.5 * 2.0 ** np.arange(nb)).sum()           # stock mean wavenumber: sparse maps of a few huge masses need smooth latents
    sig = 0.2 * g.shape[1] / (SIZE * nbar)
    if sig > 1.0:
        from cupyx.scipy.ndimage import gaussian_filter
        pad = int(4 * sig) + 1
        g = gaussian_filter(cp.concatenate([g[:, -pad:], g, g[:, :pad]], 1), sig, mode='nearest')[:, pad:-pad]
    g = (g - g.mean()) / g.std()
    up = G.resize_wrap(g, w, h)
    del g
    if latent_only:
        return up
    # fine detail: per-octave noise so each band of the final field carries the stock map's share of the variance
    rows = strip_rows(h); win = cp.asarray(np.hanning(w).astype(np.float32))
    Ps = strip_power(up[rows[0]:rows[-1] + 1], w, nb, win)
    K = 4                                                   # bands up to n ~ 2^K stock cycles come from the flow
    Vf = Ps[:K].sum() / max(t[:K].sum(), 1e-9)
    need = np.maximum(t * Vf - Ps, 0); need[:K] = 0
    M = np.zeros((nb, nb))
    for k in range(nb):
        a = np.zeros(nb); a[k] = 1.0
        M[:, k] = strip_power(field(w, h, a, rows, seed, 1), w, nb, win)
    x = np.full(nb, 1e-3)
    for _ in range(400):                                    # multiplicative non-negative least squares
        x *= (M.T @ need + 1e-12) / (M.T @ (M @ x) + 1e-12)
    # the stock maps are near-binary, so their fine-scale power is mostly cloud *edges* made by a steep transfer, not noise:
    # fit the detail octaves on the spectrum of the *output* (after the quantile map), a few damped iterations
    zm = ZonalRef(key)
    amps = np.sqrt(x)
    # real cloud texture is intermittent: dense cumulus fields beside smooth sheets and clear air. Each octave group gets a
    # smooth random envelope (lognormal, mean 1) so detail power concentrates in patches instead of being uniform grain.
    def envelope(off, octs):
        a = np.zeros(nb); a[octs] = 1.0
        z = field(w, h, a, seed=seed + off)
        z = (z - z.mean()) / z.std()
        e = cp.exp(INTERMITTENCY * z); return e / e.mean()
    groups = [(range(K, K + 3), envelope(1000, [1, 2])), (range(K + 3, K + 6), envelope(2000, [3, 4])), (range(K + 6, nb), envelope(3000, [4, 5]))]
    for it in range(9):
        d = cp.zeros((h, w), cp.float32)
        for ks, e in groups:
            ks = [k for k in ks if k < nb]
            if not ks:
                continue
            a = np.zeros(nb); a[ks] = amps[ks]
            d += field(w, h, a, seed=seed, mode=1) * e
        f = up + d * (0.35 + 0.65 * cp.clip((up + 1) / 2.5, 0, 1)); del d
        m = strip_power(zm(f)[rows[0]:rows[-1] + 1], w, nb, win); m = m / max(m.sum(), 1e-30)
        if it < 8 and m.sum() > 0:           # (a sparse layer can leave the measuring strip empty: keep the amplitudes then)
            del f
            amps[K:] *= np.clip(t[K:] / np.maximum(m[K:], 1e-9), 0.05, 4.0) ** 0.6
    print('  detail: output band share target %s\n                                got    %s' % (np.round(t, 3), np.round(m, 3)), flush=True)
    return f


def preview(img, w=4096):
    k = max(1, img.shape[1] // w)
    return img[:img.shape[0] // k * k, :img.shape[1] // k * k].reshape(img.shape[0] // k, k, img.shape[1] // k, k).mean((1, 3))


def bomb_map(name, src, size):
    """Patchwork of the stock map itself at its km scale (cloudBomb). Maps that share a `steer` map get the same patches
    (coverage, type and colour line up). Steering: the body's flow latent, or with `self` the stock map's own large scale
    stretched over the new sphere (keeps planet-scale layout such as Eve's chevron band). With `detail` (km) only the
    stock's detail finer than that is patched; the coarser part is the stock map stretched."""
    import cloudBomb as B
    from cloudMaps import MAPS
    w, h = size; mp = MAPS[name]; bo = mp['bomb']; body = body_of(name); R = R_STOCK[body]
    steer = bo.get('steer', name)
    skey = load_gray(MAPS[steer]['src'])
    L = B.lowpass(skey, R, 0.5 * bo['spacing'])
    latent = L if bo.get('self') else weather_field(body, MAPS[steer]['kind'], skey, 2048, 1024, SEED, latent_only=True)
    seed = SEED + 7 * sum(map(ord, steer))
    E = load_gray(src, rgba=bo.get('rgba', False))
    run = lambda e, vp=False: B.run(e, w, h, R * SIZE, R, bo['spacing'], seed, latent=latent, L=L,
                                    lat_jitter_deg=bo.get('latj', 6.0), vp=vp)
    if E.ndim == 2 and not bo.get('detail'):
        return run(E)
    E = E if E.ndim == 3 else E[..., None]
    if bo.get('fill'):              # colour under a coverage hole is never seen: fill it from around, so it adds no detail
        fm, thr = bo['fill']
        m = cp.asarray(load_gray(fm) > thr, cp.float32)
        mb = B.blur(m, R, bo['detail'])
        for c in range(min(3, E.shape[2])):
            e = cp.asarray(E[..., c])
            E[..., c] = cp.asnumpy(cp.where(m > 0, e, B.blur(e * m, R, bo['detail']) / cp.maximum(mb, 1e-3)))
    out = []
    for c in range(E.shape[2]):
        if bo.get('detail'):
            # stretched stock below `detail` km + the stock's detail patched at its km size, variance-preserving, its
            # amplitude set to the stretched stock's local detail amplitude (none where stock is smooth, e.g. past Eve's band)
            e = cp.asarray(E[..., c]); lp = B.blur(e, R, bo['detail']); hp = e - lp
            env = cp.sqrt(B.blur(hp * hp, R, bo['detail'])); floor = 0.05 * float(env.mean()) + 1e-3
            d = run(hp, vp=True) * G.resize_wrap(env, w, h) / cp.maximum(run(env), floor)
            o = G.resize_wrap(lp, w, h) + d; del d
        else:
            o = run(E[..., c])
        out.append(cp.asnumpy(o)); del o
    return np.stack(out, -1)


def pyro_stamp(name, src, size):
    """Isolated plumes (Laythe's pyrocumulus): each one stays where stock has it and shrinks to its stock km size."""
    from cloudMaps import MAPS
    from cupyx.scipy import ndimage as cnd
    w, h = size; body = body_of(name)
    sm = lambda a: np.asarray(Image.fromarray(np.ascontiguousarray(a).astype(np.float32)).resize((2048, 1024), Image.BOX))
    cov = load_gray(MAPS[MAPS[name].get('stamp', body + 'PyroCoverage')]['src'])
    # plume windows from the coverage map, with a margin of clear air; the far-view map's black boxes around them are
    # transparent (alpha 0), so the same windows serve all three maps and keep them aligned
    m = cp.asnumpy(cnd.binary_dilation(cp.asarray(sm(cov) > 2), iterations=4, brute_force=True))
    free = np.where(~m.any(0))[0][0]; m = np.roll(m, -free, 1)                 # no plume crosses the map edge now
    lab, n = cnd.label(cp.asarray(m)); lab = cp.asnumpy(lab)
    boxes = []
    for i in range(1, int(n) + 1):
        rr, cc = np.where(lab == i)
        boxes.append(((rr.min(), rr.max() + 1), ((cc.min() + free), (cc.max() + 1 + free))))
    a = load_gray(src, name.endswith('Scaled'))
    a = a if a.ndim == 3 else a[..., None]
    hs, ws = a.shape[:2]
    bg = np.array([np.median(a[..., c][~np.repeat(np.repeat(np.roll(m, free, 1), hs // 1024, 0), ws // 2048, 1)]) for c in range(a.shape[2])], np.float32)
    out = np.empty((h, w, a.shape[2]), np.float32); out[:] = bg
    for (r0, r1), (c0, c1) in boxes:
        lat0, lat1 = 0.5 - r1 / 1024, 0.5 - r0 / 1024                           # in half-turns (lat/pi)
        lon0, lon1 = c0 / 2048, c1 / 2048                                       # in turns
        lc, oc = (lat0 + lat1) / 2, (lon0 + lon1) / 2
        nl0, nl1 = lc + (lat0 - lc) / SIZE, lc + (lat1 - lc) / SIZE
        no0, no1 = oc + (lon0 - oc) / SIZE, oc + (lon1 - oc) / SIZE
        R0, R1 = int(np.floor((0.5 - nl1) * h)), int(np.ceil((0.5 - nl0) * h))
        C0, C1 = int(np.floor(no0 * w)), int(np.ceil(no1 * w))
        rows = np.arange(R0, R1); cols = np.arange(C0, C1)
        lat = 0.5 - (rows + 0.5) / h; lon = (cols + 0.5) / w
        sy = (0.5 - (lc + (lat - lc) * SIZE)) * hs - 0.5; sx = (oc + (lon - oc) * SIZE) * ws - 0.5
        y0 = np.clip(np.floor(sy).astype(int), 0, hs - 2); fy = np.clip(sy - y0, 0, 1)[:, None, None]
        x0 = np.floor(sx).astype(int); fx = (sx - x0)[None, :, None]
        x0 %= ws; x1 = (x0 + 1) % ws
        v = (a[y0][:, x0] * (1 - fx) + a[y0][:, x1] * fx) * (1 - fy) + (a[y0 + 1][:, x0] * (1 - fx) + a[y0 + 1][:, x1] * fx) * fy
        out[R0:R1][:, cols % w] = v
    print('  %s: %d plumes kept in place, shrunk x%.2f' % (name, len(boxes), 1 / SIZE), flush=True)
    return out


def write_sdf_for(name, img):
    """Layers that raymarch with a signed-distance map need one that fits the new coverage (else new clouds are skipped)."""
    from cloudMaps import MAPS
    if MAPS[name].get('sdf'):
        import cloudBomb as B
        B.write_sdf(os.path.join(DIR, name + 'SDF.sdf'), B.sdf(img))


def make(name, src, size, kind):
    """src: path in GAME. kind 'bc4' (R channel) or 'png' (RGBA, colour from luminance quantiles)."""
    w, h = size
    if kind == 'wx_pyro':
        img = pyro_stamp(name, src, size)
        if img.shape[2] == 1:
            write_dds(os.path.join(DIR, name + '.dds'), cp.asarray(img[..., 0]))
            write_sdf_for(name, cp.asarray(img[..., 0]))
        else:
            Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGBA').save(os.path.join(DIR, name + '.png'))
        print('wrote', name, flush=True); return
    if kind == 'wx_dust':
        import dustStorms
        img = dustStorms.run(w, h)
        write_dds(os.path.join(DIR, name + '.dds'), img)
        write_sdf_for(name, img)
        print('wrote', name, flush=True); return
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
    from cloudMaps import MAPS
    if MAPS.get(name, {}).get('bomb'):
        f = bomb_map(name, src, size)
        if f.ndim == 3:              # colour / flow / multi-channel maps: every channel patched alike, written as they are
            f = np.clip(np.rint(f), 0, 255).astype(np.uint8)
            Image.fromarray(f[..., 0] if f.shape[2] == 1 else f, {1: 'L', 3: 'RGB', 4: 'RGBA'}[f.shape[2]]).save(os.path.join(DIR, name + '.png'))
            print('wrote', name, flush=True); return
    elif kind.startswith('wx'):
        f = weather_field(body_of(name), kind, key, w, h, seed, name=name)
    else:
        amps, target, m = calibrate(key, w, h, seed)
        print('  %s amps %s\n   target %s\n   got    %s' % (name, np.round(amps, 2), np.round(target, 3), np.round(m, 3)), flush=True)
        f = field(w, h, amps, seed=seed)
    if kind in ('bc4', 'wx_cov', 'wx_type', 'wx_top', 'wx_cirrus', 'wx_storm', 'wx_fog', 'wx_cell'):
        img = ZonalRef(key)(f) if (kind.startswith('wx') or kind == 'bc4') else quantile_map(f, key.ravel())
        if not bool(cp.isfinite(f).all()) or float(img.std()) < 1.0:
            raise RuntimeError('%s: blank or non-finite map' % name)
        write_dds(os.path.join(DIR, name + '.dds'), img)
        write_sdf_for(name, img)
        if os.environ.get('PREVIEW'):
            Image.fromarray(cp.asnumpy(cp.clip(preview(img), 0, 255).astype(cp.uint8))).save(os.path.join(os.environ['PREVIEW'], name + '.png'))
    else:
        # colour = mean stock RGBA per luminance quantile
        order = np.argsort(key.ravel())
        q = 1024
        lut = cp.asarray(np.stack([np.array([x.mean() for x in np.array_split(a[..., c].ravel()[order], q)]) for c in range(4)], -1).astype(np.float32))
        if kind == 'wxpng':      # zonal stock distribution, then the colour for that luminance
            y = ZonalRef(key)(f)
            ks = cp.asarray(np.sort(key.ravel()[::17]).astype(np.float32))
            t = cp.searchsorted(ks, y.ravel()) / float(len(ks)) * (q - 1); del y
        else:
            fs = cp.quantile(f[::7, ::7].ravel(), cp.linspace(0, 1, 4097))
            t = cp.clip(cp.searchsorted(fs, f.ravel()) / 4096.0, 0, 1) * (q - 1)
        i0 = cp.floor(t).astype(cp.int32); fr = (t - i0)[:, None]
        img = lut[i0] * (1 - fr) + lut[cp.minimum(i0 + 1, q - 1)] * fr
        Image.fromarray(cp.asnumpy(cp.clip(img, 0, 255).astype(cp.uint8)).reshape(h, w, 4), 'RGBA').save(os.path.join(DIR, name + '.png'))
    del f
    cp.get_default_memory_pool().free_all_blocks()
    print('wrote', name, flush=True)


if __name__ == '__main__':
    from cloudMaps import MAPS, write_cfg
    want = sys.argv[1:]
    os.makedirs(DIR, exist_ok=True)
    for name, m in MAPS.items():
        if want and not (set(want) & set(m['bodies'])) and name not in want:
            continue
        if not os.environ.get('FORCE') and any(os.path.exists(os.path.join(DIR, name + e)) for e in ('.dds', '.png')):
            continue
        make(name, m['src'], m['size'], m['kind'])
    write_cfg([b for b in want if b in ('Kerbin', 'Laythe', 'Duna', 'Eve', 'Jool')])

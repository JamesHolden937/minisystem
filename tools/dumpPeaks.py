"""Highest terrain (m above datum radius) of every solid body, sampled over kRPC: 3 deg grid, then the 5 best points
refined.  Usage: <krpc python> tools/dumpPeaks.py [port] [out]"""
import sys, json, krpc
port = int(sys.argv[1]) if len(sys.argv) > 1 else 50200
out = sys.argv[2] if len(sys.argv) > 2 else 'data/live/peaks.json'
c = krpc.connect(name='peaks', port=port); res = {}
for n, b in sorted(c.space_center.bodies.items()):
    if n in ('Sun', 'Jool') or not b.has_solid_surface: continue
    pts = sorted(((b.surface_height(la, lo), la, lo) for la in range(-90, 91, 3) for lo in range(-180, 180, 3)), reverse=True)[:5]
    best = pts[0]
    for h, la, lo in pts:
        step = 1.5
        while step > 0.01:
            h2, a2, o2 = max((b.surface_height(la+i*step, lo+j*step), la+i*step, lo+j*step) for i in (-1, 0, 1) for j in (-1, 0, 1))
            if h2 > h: h, la, lo = h2, a2, o2
            else: step /= 2
        best = max(best, (h, la, lo))
    res[n] = round(best[0], 1); print(n, res[n], flush=True)
json.dump(res, open(out, 'w'), indent=1)

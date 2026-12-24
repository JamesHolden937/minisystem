#!/usr/bin/env python3
"""flicker.py DIR: reads munTour.py night's pictures; pixels that change by more than 6 of 255 between neighbours in time, and a map of the largest change (x10) beside the brightened picture."""
import glob, re, sys
import numpy as np
from PIL import Image
D = sys.argv[1]; sets = {}
for f in glob.glob(f"{D}/*_[0-9].png"): sets.setdefault(re.sub(r"_\d\.png$", "", f), []).append(f)
rows = []
for k in sorted(sets):
    a = np.stack([np.asarray(Image.open(f).convert("RGB")).astype(np.int16) for f in sorted(sets[k])]); d = np.abs(np.diff(a, axis=0)).max(-1); H, W = d.shape[1:]; d[:, H // 2 - 40:H // 2 + 40, W // 2 - 40:W // 2 + 40] = 0
    print(f"{k.split('/')[-1]:28} pixels changing: " + " ".join(f"{100 * (x > 6).mean():.2f}%" for x in d) + f"   largest {d.max()}   mean brightness {a.mean():.1f}")
    im = np.concatenate([np.clip(a[0] * 10, 0, 255).astype(np.uint8), np.repeat(np.clip(d.max(0) * 10, 0, 255).astype(np.uint8)[..., None], 3, -1)], 1); rows.append(Image.fromarray(im).resize((1600, 450)))
s = Image.new("RGB", (1600, 450 * len(rows))); [s.paste(r, (0, 450 * i)) for i, r in enumerate(rows)]; s.save(f"{D}/flicker.png")

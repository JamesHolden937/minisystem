#!/usr/bin/env python3
"""Does a clip move smoothly? clipCheck.py CLIP.mp4 [OUT.png]: change from frame to frame (a jump shows as a spike: largest / median), share of the change that sliding explains, and a sheet of 9 frames. W, H: size to look at; GAP: frames between the two pictures compared."""
import os, subprocess, sys
import numpy as np
from PIL import Image
f = sys.argv[1]; W = int(os.environ.get("W", 800)); H = int(os.environ.get("H", 450)); GAP = int(os.environ.get("GAP", 6))
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout; a = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)
d = np.abs(np.diff(a, axis=0)).mean((1, 2)); med = np.median(d); top = np.argsort(d)[::-1][:8]; print(f"{f}: {len(a)} frames, change a frame: median {med:.3f}, 95 % {np.percentile(d, 95):.3f}, largest {d.max():.3f} = {d.max() / max(med, 1e-6):.1f} x median, at frames {sorted(map(int, top + 1))}")
# blocks of 50 px: the shift between frames `gap` apart by phase correlation, and what is left after undoing it
gap = GAP; B = 50; left = still = 0; moves = []; win = np.outer(np.hanning(B), np.hanning(B))
for k in range(0, len(a) - gap, max(1, len(a) // 12)):
    for y in range(B, H - 2 * B, B):
        for x in range(B, W - 2 * B, B):
            p, q = a[k, y:y + B, x:x + B], a[k + gap, y:y + B, x:x + B]
            if p.std() < 6 or np.abs(p - q).mean() < 1: continue
            F = np.fft.fft2((p - p.mean()) * win) * np.conj(np.fft.fft2((q - q.mean()) * win)); c = np.fft.ifft2(F / (np.abs(F) + 1e-3)).real; j, i = np.unravel_index(c.argmax(), c.shape); j = j - B if j > B // 2 else j; i = i - B if i > B // 2 else i
            if abs(i) > 20 or abs(j) > 20: continue
            r = a[k + gap, y - j:y - j + B, x - i:x - i + B]
            if r.shape != p.shape: continue
            still += np.abs(p - q).mean(); left += min(np.abs(p - r).mean(), np.abs(p - q).mean()); moves.append((-i, -j))
if moves: m = np.array(moves); print(f"  sliding explains {100 * (1 - left / still):.0f} % of the change in {len(moves)} blocks; shift over {gap} frames (of {W} px): median {np.median(m[:, 0]):+.0f} {np.median(m[:, 1]):+.0f}, spread {m[:, 0].std():.1f} {m[:, 1].std():.1f}")
if len(sys.argv) > 2:
    n = [int(x) for x in np.linspace(0, len(a) - 1, 9)]; raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vf", "select='" + "+".join(f"eq(n\\,{x})" for x in n) + "',scale=640:360,tile=3x3", "-frames:v", "1", "-y", sys.argv[2]], check=True)

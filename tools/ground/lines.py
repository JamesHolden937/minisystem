#!/usr/bin/env python3
"""Heights of snow line (r), tree line (g), chalk (b) and ice share (a) of our Kerbin for the ground shader, out of the game's map: lines.py -> logs/ground/lines.png, 2048 x 1024, 16 m a step, north at the top, longitude -180 at the left"""
import os, struct
import numpy as np
from PIL import Image
H = os.path.dirname(os.path.realpath(__file__)); F = H + "/../../GameData/MiniSystem/PluginData/Kerbin/ground.bin"
with open(F, "rb") as f: w, h, lw, lh = struct.unpack("<8x4i", f.read(24))
size = os.path.getsize(F); head = size - w * h * 4 - lw * lh * 16; L = np.memmap(F, "u1", "r", head + w * h * 4, (lh, lw, 16)); k = lw // 2048; a = np.stack([np.asarray(L[..., i], "f4").reshape(lh // k, k, lw // k, k).mean((1, 3)) for i in (9, 10, 12, 6)], -1)
o = np.zeros(a.shape[:2] + (4,), "u1"); o[...] = np.clip(a + .5, 0, 255); Image.fromarray(o, "RGBA").save(H + "/../../logs/ground/lines.png"); # what kind of ground, as settings that run into each other (Common.cginc, Kinds): r dry, g wet, b cold (tundra), a badlands
def layer(i): return np.asarray(L[..., i], "f4").reshape(lh // k, k, lw // k, k).mean((1, 3)) / 255
m = np.clip((layer(11) - .02) / .93, 0, 1); dry = np.maximum(layer(8), .15 * (1 - m * m * (3 - 2 * m)))
Image.fromarray(np.clip(np.stack([dry, layer(14), layer(5), layer(4)], -1) * 255 + .5, 0, 255).astype("u1"), "RGBA").save(H + "/../../logs/ground/params.png")
print("map", w, h, "layers", lw, lh, "head", head, "->", o.shape)
if __name__ == "__main__":
    for la, lo in (28.05, -49.5), (2.67, -78.4), (28.66, -48.46): y, x = int((.5 - la / 180) * o.shape[0]), int((lo / 360 + .5) * o.shape[1]); s = o[y - 2:y + 3, x - 2:x + 3, :2].astype(int) * 16; print(la, lo, "snow line round it", s[..., 0].tolist(), "tree line", s[2, 2, 1])

#!/usr/bin/env python3
"""Pictures side by side: sheetOf.py OUT.png WIDTH_EACH COLUMNS PICTURE.. (run with .venv)"""
import sys
from PIL import Image
o, w, n, f = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]; p = [Image.open(x).convert("RGB") for x in f]; p = [x.resize((w, x.height * w // x.width), Image.LANCZOS) for x in p]; h = max(x.height for x in p)
s = Image.new("RGB", (w * n, h * -(-len(p) // n))); [s.paste(x, (w * (i % n), h * (i // n))) for i, x in enumerate(p)]; s.save(o)

#!/usr/bin/env python3
"""Parallax's grass for the lab, from the user's installed mod (never into git): models by canopy/lab/mu.py, pictures out of its bundle by Pics.cs"""
import os, re
H = os.path.dirname(os.path.realpath(__file__)); f = H + "/../kerbin/game/canopy/lab/mu.py"; s = open(f).read()
s = re.sub(r"NAMES = .*", 'NAMES = "bettergrassUV bettergrassUV2 grassbillboard".split()', s); s = re.sub(r"; OUT = .*", f'; OUT = "{H}/../../logs/ground"', s, count=1); exec(compile(s, f, "exec"))

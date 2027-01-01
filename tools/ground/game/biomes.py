import os, sys, json, time, importlib
# Parallax and ours, close and wide, every biome at noon: biomes.py [BIOME ..] -> logs/ground/biomes/. Spots: biomes.json. Test copy already started; for clear sky move EVE and MiniSystemWeather.dll out of it first
S = os.path.dirname(os.path.abspath(__file__)); H = os.path.expanduser("~"); sys.path.insert(0, S); T = importlib.import_module("try"); L = T.L
O = H + "/minisystem/logs/ground/biomes"; os.makedirs(O, exist_ok=True); spots = json.load(open(S + "/biomes.json"))
for k in sys.argv[1:] or spots:
    la, lo, h, name = spots[k]
    for d, up, pi in ("close", 1.7, 12), ("wide", 220, 16):
        if k == "water": up += -h
        v = f"{k}_{d}"; T.VIEWS[v] = (la, lo, up, 40, pi, 60); T.go(v, 90); T.pause(1)
        try:
            for o, w in ("now", 12), ("ours", 4): T.option(o); time.sleep(w); L.shot(f"{O}/{v}_{o}.png")
        finally: T.pause(0)
        print(v, "done", flush=True)

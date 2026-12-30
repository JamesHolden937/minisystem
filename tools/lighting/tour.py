"""tour.py LABEL [VIEW..]: the same views, with cost, whatever is installed: logs/lighting/tour/LABEL_VIEW.png. The shuttle must stand on the pad (start.py)."""
import sys, time, lightLab as L, tour_views as V
n = sys.argv[1]
for v in sys.argv[2:] or ["storm", "close", "night", "bE", "side", "needle", "orbit"]: V.go(v); time.sleep(3); L.shot(f"{L.LAB}/tour/{n}_{v}.png"); L.cost(f"{n} {v}", 2)

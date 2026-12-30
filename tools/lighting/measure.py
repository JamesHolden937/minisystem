"""measure.py VIEW[:SUN]..: light in numbers (LightProbe.measure) at the tour's views, picture beside it: logs/lighting/tour/m_VIEW.png"""
import sys, time, lightLab as L, tour_views as V
L.light("watch")
for a in sys.argv[1:]:
    v, _, e = a.partition(":"); V.go(v)
    if e: V.sun(float(e)); time.sleep(3)
    time.sleep(3); print("==", a, L.light("state").split("|")[0]); print(L.light("measure"), flush=True); L.shot(f"{L.LAB}/tour/m_{v}.png")
L.light("watch", on=0)

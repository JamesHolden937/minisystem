"""Night launch from the pad with Natural Light on and off (the shuttle on the pad, start.py): nl_launch.jpg"""
import time, math, subprocess, lightLab as L, tour_views as V, nl
o = L.LAB + "/tour/"; V.sun(-25, 0); V.cam(4, 140, 90); L.call("GpuProbe.go"); time.sleep(4)
for m in ("on", "off", "on"): nl.mode(m); time.sleep(1.2); L.shot(f"{o}nl_launch_{m}.png")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", o + "nl_launch_off.png", "-i", o + "nl_launch_on.png", "-filter_complex", "[0]scale=1200:-1[a];[1]scale=1200:-1[b];[a][b]vstack", o + "nl_launch.jpg"])

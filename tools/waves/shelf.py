"""shelf.py: the shallow sea by the space center from 6 km up, Scatterer's sea and Natural Ocean; logs/waves/shelf.jpg"""
import sys, time, subprocess, os; sys.path.insert(0, os.path.expanduser("~/minisystem/tools/lighting"))
import lightLab as L, scout as S; O = os.path.expanduser("~/minisystem/logs/waves/")
S.go("coast", h=6000, el=40, pitch=35, dist=60, settle=8)
for n, v in (("on", "True"), ("off", "False")): L.put("NaturalOcean.Ocean.On.Value", v); time.sleep(5); L.shot(f"{O}shelf_{n}.png")
L.put("NaturalOcean.Ocean.On.Value", "True"); subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", O + "shelf_off.png", "-i", O + "shelf_on.png", "-filter_complex", "[0]scale=960:-1[a];[1]scale=960:-1[b];[a][b]vstack", O + "shelf.jpg"], check=True)

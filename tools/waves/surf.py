"""surf.py [WIND] [WAIT s]: is the foam at the shore a start-up effect? Shore from 60 m, 4 pictures; then with Scatterer's sea stopped too, with cost. logs/waves/surf_*.jpg"""
import sys, time, os, subprocess; sys.argv += ["6", "25"][len(sys.argv) - 1:]; W, T = float(sys.argv[1]), float(sys.argv[2])
import importlib.util as U; s = U.spec_from_file_location("trysea", os.path.dirname(os.path.abspath(__file__)) + "/try.py"); A = U.module_from_spec(s); s.loader.exec_module(A); L = A.L; O = A.O
L.put(A.ON, "True"); A.wind(W); A.places(35, 1); A.view("shore"); A.wind(W); time.sleep(T)
for i in range(3): L.shot(f"{O}surf_{i}.png"); time.sleep(1)
L.cost("shore, ocean on, settled", 3)
try: L.put("NaturalOcean.OtherSeas.OnRetooled", "False"); time.sleep(4); L.shot(O + "surf_3.png"); L.cost("shore, ocean on, Scatterer's sea stopped", 3); print(L.call("GpuProbe.get", path="NaturalOcean.OtherSeas.Report"))
finally: L.put("NaturalOcean.OtherSeas.OnRetooled", "True")
subprocess.run(["ffmpeg", "-y", "-v", "error", *sum((["-i", f"{O}surf_{i}.png"] for i in range(4)), []), "-filter_complex", "".join(f"[{i}]scale=960:-1[a{i}];" for i in range(4)) + "[a0][a1][a2][a3]xstack=inputs=4:layout=0_0|960_0|0_540|960_540", O + "surf.jpg"], check=True)

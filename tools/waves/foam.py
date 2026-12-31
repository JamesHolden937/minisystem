"""foam.py: the shore with Natural Ocean's own sliders for less foam. logs/waves/foam.jpg"""
import sys, time, os, subprocess, importlib.util as U; s = U.spec_from_file_location("trysea", os.path.dirname(os.path.abspath(__file__)) + "/try.py"); A = U.module_from_spec(s); s.loader.exec_module(A); L = A.L; O = A.O; P = "NaturalOcean.Ocean."
def put(rough, white, clears): [L.put(P + k + ".Value", str(v)) for k, v in (("Rough", rough), ("Whitecaps", white), ("FoamClears", clears))]; A.wind(5); time.sleep(9)
A.places(35, 1); A.view("shore"); M = [(1, 1, 1), (1, 1, 3), (1, 0, 3), (.3, 1, 3)]
for i, m in enumerate(M): put(*m); L.shot(f"{O}foam_{i}.png")
put(1, 1, 1); subprocess.run(["ffmpeg", "-y", "-v", "error", *sum((["-i", f"{O}foam_{i}.png"] for i in range(4)), []), "-filter_complex", "".join(f"[{i}]scale=960:-1[a{i}];" for i in range(4)) + "[a0][a1][a2][a3]xstack=inputs=4:layout=0_0|960_0|0_540|960_540", O + "foam.jpg"], check=True)

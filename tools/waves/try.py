"""try.py VIEW:WIND ..: Natural Ocean (on) and Scatterer's sea (off) from the same spot, with cost; logs/waves/VIEW_WIND_{on,off}.png and a sheet. VIEW: see VIEWS (place, height of craft m, pitch, distance, heading)."""
import re, sys, time, math, os, subprocess
sys.path.insert(0, os.path.expanduser("~/minisystem/tools/lighting"))
import lightLab as L, scout as S
O = os.path.expanduser("~/minisystem/logs/waves/"); ON = "NaturalOcean.Ocean.On.Value"
VIEWS = dict(shore=("shore", 60, 8, 90, None), beach=("shore", 12, 4, 40, None), sea=("open", 15, 4, 40, 80), high=("open", 2500, 25, 60, 80), sunset=("open", 15, 3, 40, 270))
S.PL["open"] = (*S.at(60, -6), 80)
def view(v, el=None, morning=1):
    p, h, pitch, dist, hd = VIEWS[v]
    if hd is not None: S.PL[p] = (*S.PL[p][:2], hd)
    S.go(p, h=h, el=el, morning=morning, pitch=pitch, dist=dist, settle=4)
def found(land, n=400): return [tuple(map(float, x)) for x in re.findall(r"(-?[\d.]+) (-?[\d.]+) ([\d.]+) worst", L.call("WindProbe.clear", land=land, n=n))]
def places(el, morning):
    """clear coast and clear open sea of our own weather once the Sun stands right (that moves time, and the weather with it) -> S.PL"""
    S.PL["open"] = (4.57, 13., 80); S.go("open", h=15, el=el, morning=morning, settle=6); lo = 13.
    for n, land in (("shore", 1), ("open", 0)): S.PL[n] = min(found(land), key=lambda p: abs((p[1] - lo + 180) % 360 - 180) + .3 * abs(p[0])); print(n, S.PL[n])
def wind(w): return L.call("WindProbe.wind", east=-w * .97, north=-w * .22)
if __name__ == "__main__":
    os.makedirs(O, exist_ok=True); last = None; low = "sunset" in sys.argv[1]; places(4 if low else 35, 0 if low else 1)
    for a in sys.argv[1:]:
        v, _, w = a.partition(":")
        if v != last: view(v); last = v
        L.put(ON, "True"); print(a, wind(float(w or 5))); time.sleep(5); f = f"{O}{v}_{w}"
        L.shot(f + "_on.png"); L.cost(f"{a} ocean on", 2); L.put(ON, "False"); time.sleep(3); L.shot(f + "_off.png"); L.cost(f"{a} ocean off", 2); L.put(ON, "True")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f + "_off.png", "-i", f + "_on.png", "-filter_complex", "[0]scale=1280:-1[a];[1]scale=1280:-1[b];[a][b]vstack", f + ".jpg"], check=True)

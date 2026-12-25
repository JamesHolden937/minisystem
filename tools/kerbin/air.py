"""Kerbin's air temperature as the game computes it, and what follows from it: where snow lies, where trees end. One thermometer for the whole planet.

Game (FlightIntegrator): T = height curve + sunMult(height) * (latBias(lat) + latSunMult(lat) * sun). Curves: data/live/airTemp.txt (tools/farm/airTemp.py). Kerbin has no tilt, so no seasons:
the daily mean is the whole climate. Trees grow where it is above 5.5 C (tree lines near Earth's equator, where there are no seasons either, stand at 5 to 6.5), snow stays where it is below 0 C."""
import os

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FREEZE = 72.                             # latitude where the sea's shore freezes: stock's grassland ends at 70, its ice begins at 72 (south) to 77 (north)
ICEAGE = 10.                             # an ice age was this much colder, K: decides which valleys glaciers cut
TREES = 5.5
AIR = {p[1]: np.array(p[2:], float) for p in (l.strip().split(",") for l in open(f"{ROOT}/data/live/airTemp.txt")) if p[0] == "Kerbin" and p[1] != "info"}
at = lambda k, x: np.interp(x, np.arange(len(AIR[k])) * (100. if k in ("height", "sunMult") else 1.), AIR[k])


def bias(la, stock=False):
    """The game's latitude term, K. Ours [P]: the game's own up to 30 deg and at the pole, milder between, so that the daily mean at sea level is 0 C at FREEZE.
    With the game's own it is 0 C at 45 deg already, and stock's green land between 45 and 70 deg would lie under snow."""
    la = np.abs(la)
    if stock:
        return at("latBias", la)
    k = -(AIR["height"][0] - 273.15) - .5 * at("latSunMult", FREEZE)
    return np.where(la < 30, at("latBias", la), np.where(la < FREEZE, k * (np.maximum(la - 30, 0) / (FREEZE - 30)) ** 1.5, k + (AIR["latBias"][90] - k) * np.clip((la - FREEZE) / (90 - FREEZE), 0, 1) ** 1.3))


def warmth(la, h=0., sun=.5, stock=False):
    """Air temperature in C at latitude and height (m). sun: 0 coldest hour, .5 daily mean, 1 warmest."""
    return at("height", h) + at("sunMult", h) * (bias(la, stock) + sun * at("latSunMult", np.abs(la))) - 273.15


def level(la, c=0., stock=False):
    """Height in m above which the daily mean stays under c."""
    z = np.arange(0, 8001, 50.)
    f = lambda a: float(np.interp(-c, -warmth(a, z, stock=stock), z)) if warmth(a, stock=stock) > c else 0.
    return np.array([f(a) for a in la]) if np.ndim(la) else f(la)


if __name__ == "__main__":
    print("lat   sea level C  (game's own)   trees to m   snow from m  (game's own)   ice age glaciers from m")
    for a in (0, 10, 20, 30, 40, 50, 60, 65, 70, 72, 80, 90):
        print(f"{a:3d}   {warmth(a):8.1f}     {warmth(a, stock=True):8.1f}     {level(a, TREES):8.0f}     {level(a):8.0f}      {level(a, stock=True):8.0f}      {level(a, ICEAGE):8.0f}")

"""The one place the scale factors live.  layout.py, genPatch.py, check.py and verify.py read this."""
F = 0.02   # planet semi-major axes (heliocentric) (user, 2026-12-03: 'F = 0.02 is small enough'); was 0.02042, from 0.0237/boost 1.5
SUN_BOOST = 1.2      # Kerbol GM relative to F (user, 2026-12-03: lowest value that keeps every planet pair dearer than unpatched; was 1.5)
G = F * SUN_BOOST    # Kerbol gravitational parameter
H = 0.5      # moon semi-major axes (moons of planets)
SUN_FACTOR = 2.0   # the Sun's apparent size relative to stock (user, 2026-11-25: twice as large)
SUN_RADIUS = F * SUN_FACTOR   # Kerbol radius scale; F alone would keep the apparent size stock
H_PARENT = {'Kerbin': 0.48}   # per-planet moon scale overriding H.  Mun closer (user, 2026-11-26); Jool's moons stay at H (user, 2026-11-25)
MOON_MARGIN = 0.95 # a moon's apoapsis + SOI must stay within this fraction of its parent's SOI

# Rearranged moons.  Everything else about them (LAN, argument of periapsis, mean anomaly) stays stock.
MUN_RETROGRADE = True     # user, 2026-11-26: the same orbit plane, flown backwards (harder from the pad: launch west)
MUN_INC = 20.0            # degrees (of the plane; the written inclination is 180 - this when retrograde): tilts Mun's orbit so its shadow misses Kerbin most new moons (24 % total eclipses at 20, 100 % at 0)
IKE_INC = 30.0            # degrees: Ike eclipsed Duna at every new moon at 0.2 deg (38 % at 30, 100 % at 10)
MINMUS_PARENT = 'Mun'     # Minmus becomes a moon of Mun ...
SIZE = 2.5   # user, 2026-12-19: every body 2.5x (TPR's "Quarter" scale: radius, GM, every SMA x2.5, Kerbol too, so SOIs and every ratio hold; F, G, H stay relative to that base: data/live/bodies_quarter.json)
MINMUS_PERI = 0.45e6 * SIZE      # ... with this periapsis around Mun (absolute); the apoapsis is whatever gives the SOI floor
MINMUS_INC = 30.0         # degrees
GILLY_INC = 90.0          # degrees (user, 2026-11-26: as steep as possible short of retrograde).  Gilly's orbit is circular, as small as the SOI floor allows
# SOI floor (user, 2026-11-25): every SOI reaches at least one body radius above the highest terrain, SOI >= 2R + peak
# (data/live/peaks.json, tools/dumpPeaks.py).  Gilly and Minmus are sized from it; the rest pass without help.
FLOOR_RELAX = {'Gilly': 0.88}   # per-moon factor on that floor (user, 2026-11-26: Gilly's SOI 12 % smaller, ~9 km above its peak)
SOI_HEADROOM = 1.005      # their SOI = floor x this
EELOO_MA = 4.362         # Eeloo mean anomaly at epoch (rad; stock 3.14).  The 3:2 resonance fixes the geometry, so this phase
                          # lifts the Jool-Eeloo closest approach from 2.36 to 9.4 SOI sums at F=0.2 (phaseEeloo.py).

RETRO_PLANETS = {'Eve', 'Duna', 'Jool', 'Eeloo'}   # user, 2026-12-02: every other planet (Moho, Eve, Kerbin, Duna, Dres, Jool, Eeloo) flown backwards.
                          # Eeloo goes with Jool: a retrograde Jool alone sweeps through Eeloo's SOI.  EELOO_MA is the prograde-frame phase; layout.oriented() flips it.
RETRO_MOONS = {'Laythe', 'Tylo', 'Pol'}    # user, 2026-12-02: Jool's moons alternate, inner to outer (Laythe, Vall, Tylo, Bop, Pol): neighbours fly opposite ways.
                          # Mun's retrograde orbit is MUN_RETROGRADE above.  Closest approaches don't change (coplanar/circular geometry is direction-blind).
# User, 2026-12-03: Jool's moon-to-moon hops dearer (Laythe-Tylo was 0.88 of stock).  Prograde-frame (inclination, LAN) in degrees, found by a random search on
# docs/engine.js direct costs (every Jool-moon pair >= 1.38 x stock); Bop keeps its stock 15 deg / 10 deg.  Jool has no surface, so arrival costs are unchanged.
MOON_TILT = {'Laythe': (28.0, 158.0), 'Vall': (18.0, 207.0), 'Tylo': (28.0, 321.0), 'Pol': (33.0, 64.0)}

# User, 2026-12-02: within-group transfers harder (<= 10 deg each).  Prograde-frame inclination and LAN, from tools/tiltPlanes.py: mean relative
# inclination inside the prograde (Moho, Kerbin, Dres) and retrograde (Eve, Duna, Jool, Eeloo) groups 4.9 -> 15.1 deg, minimum 1.3 -> 10.0.
# Longitude of periapsis (LAN + argpe) is kept, so each ellipse points where it did.  Kerbin stays at 0.  None disables.
PLANET_TILT = {n: (v['inc'], v['lan']) for n, v in __import__('json').load(open(__import__('os').path.join(__import__('os').path.dirname(__file__), '..', 'data', 'tilt.json'))).items() if n != 'Kerbin'}

# User, 2026-12-03: Gilly and Minmus are not moons: they orbit the Sun with their home planet's SMA and loop around it (tilted relative orbit, about a circle in the
# planet's frame).  Their cost from the home planet's low orbit is tuned to the stock moon's (tools/nearTune.mjs).  Offsets from the planet's written elements:
# ecc absolute, di/dw/dl degrees, dM radians, ratio = SMA ratio.  Empty dict = the old moon design (MINMUS_*, GILLY_*).
NEAR = {'Gilly': dict(home='Eve', ecc=0.073, di=6.28, dw=35.4, dM=-0.501, dl=7.1),        # relative orbit 25.1-27.5 Mm from Eve; dv 1425 from Eve's low orbit (stock moon 1476)
        'Minmus': dict(home='Kerbin', ecc=0.065, di=6.31, dw=89.9, dM=1.248, dl=198.6)}   # 33.9-35.6 Mm from Kerbin; dv 1085 (stock 1079)

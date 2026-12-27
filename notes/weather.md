# Weather for Kerbin: offline proof of concept (2026-12-26)

Nothing of it is in the game. User: "how far could we get from a full weather system without making it really expensive?", then "build an offline proof of concept ... build up to level 3, see how performance looks".

```
.venv/bin/python tools/weather/prep.py                  # logs/weather/in_{512,1024}.bin: land, heights, mean winds (climate.py), temperature (air.py). Needs logs/procKerbin/climate.npz
tools/weather/build.sh                                  # logs/weather/weather
logs/weather/weather bench logs/weather/in_512.bin      # ms a step on one thread, every level
logs/weather/weather check logs/weather/in_512.bin      # repeatable? save and load? start from nothing
logs/weather/weather run IN LEVEL DAYS STEP EVERY OUT [SKIP] [knob=value ..]     # knobs: struct Knobs in weather.h
.venv/bin/python tools/weather/draw.py sheet|film|mean ..                        # pictures, video, rain against climate.py
.venv/bin/python tools/weather/closeup.py RUN.bin W FRAME OUT.png                # the painted cloud map ruled by the weather and by mountains, 576 m a pixel
```
Days here are 86400 s.

## Levels (`weather.h`, one thread, plain arrays, no allocation after `open()`)
1. **Rules:** mean humidity, hour of the day, slope against the mean wind. No memory.
2. **Live moisture:** climate.py's water cycle in steps, winds are its means plus 14 lows and 18 tropical swirls on paths that follow from the clock.
3. **Live winds:** two layers of air, quasi-geostrophic: potential vorticity rides on the wind (semi-Lagrangian, cubic), winds follow from it (Fourier along the rows, one tridiagonal solve per wave). Lows, highs and fronts form by themselves
   where temperature falls towards the poles; terrain bends the wind; rain's heat feeds storms. Near the equator this theory fails, so trade winds and tropical swirls stay prescribed (blend at 30 to 44 deg).

Air that has just rained rests for some hours (`spent`): without it the rain belt was one solid ribbon.

## Measured (Ryzen 7800X3D, one thread, clang -O3, x86-64-v3; median ms a step)
| Grid | Level 1 | Level 2 | Level 3 | Level 3 with 6 other cores busy | Memory |
|---|---|---|---|---|---|
| 512 x 256 (18 km) | .6 | 7.1 | 6.6 | 8.4 | 31 MB |
| 1024 x 512 (9 km) | 2.6 | 30 | 27 | 29 | 122 MB |

- One step covers 900 to 1800 s of game time. At 512 with 1800 s steps: next to nothing at 1x, .4 % of a core at 1000x, 37 % at 100,000x. The 1024 grid cannot keep up at 100,000x.
- **Step limit:** 2400 s ran clean over 110 days, 3000 s broke once, 3600 s all the time. Use at most 1800. 600 days at 1800 s were stable (512). A broken wind restarts the winds instead of reading outside the arrays.
- Two runs are bit-identical; so is a run after save and load (9.4 MB raw floats; not tried smaller). From nothing, rain and humidity settle in 5 to 10 days = 3 to 6 s of work.
- The CPU has an unusually large cache (96 MB): others will be slower, above all at 1024.
- Rain on land against climate.py, order of places: level 2 .72, level 3 about .3 (1 = same). Level 3 rains too much at the equator (4800 mm a year, climate.py 3900) and beyond 70 deg (700, 70). Amounts are not tuned; do that before rain decides anything visible.

## Traps
- Tracing air back along a great circle brings it in from 0.4 km nearer the equator every step: a steady false east wind of 10 m/s. Trace along latitude and longitude.
- The trade winds must not carry the planet's own turning (f) with them: they already contain it.
- Do not "correct" the change of `kd2` with latitude in q: the storms then grow without end.
- climate.py turns its Kerbin once in 32252.5 s (about the solar day); the sidereal day is 28820 s, used here. Not changed there: the land was made with it.

## For the game (planned, not built)
- **Thread:** own low-priority thread that calls a C++ library, as `kerbinGround.dll` is built; not a Burst job, which would hold one of the workers BurstPQS needs for terrain. The main thread only picks up finished maps.
- **What is seen** stays EVE's: a plugin swaps `CloudCoverage`, `CloudType` and the SDF of the layer's materials for render textures (EVE's painter does so). Its shader knows no terrain. The simulated cover sets how much of the painted map shows
  (`closeup.py`: rank of the painted value against the cover), slope against wind adds cloud upwind and takes it away downwind.
- Main drift stays EVE's rotation; the simulated fields must be shifted by the same angle.
- Heights: `minAltitude`/`maxAltitude` of the cloud types go into a 128 x 128 table (type x height), so raised types cost nothing under the layer's ceiling (7.45 km).
- **Not tested:** anything in the game; the Windows build (needs own sin, atan2, exp); GPU cost and memory of the swapped maps; terrain and weather threads together.
- Other mods (2026-12): Kerbal Weather Project (MIT) plays back a climate model for stock Kerbin, no clouds; Windy makes wind by terrain, clouds only planned; none found that drives EVE.

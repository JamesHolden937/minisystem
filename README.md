# minisystem

A mod for KSP (built and tested on KSP Retooled 1.13) that makes the Kerbol system compact: every body 2.5x the stock
radius with stock surface gravity, and planets on 1/20 of their stock orbits. It is a set of Kopernicus and
TPR patches for ModuleManager, a few small plugins, and the tools that design, generate and check them.

**Delta-v map:** an interactive page with low-orbit to low-orbit delta-v and travel time between the planets and moons, compared with the
unpatched system, with bi-elliptic transfers, gravity assists and a live porkchop plot. It lives in [`docs/`](docs) and is served by
GitHub Pages. Gilly and Minmus orbit the Sun in this design and are not on it.

## What is in `GameData/MiniSystem`

| File | Does | Written by |
|---|---|---|
| `MiniSystem.cfg` | orbits, Sun, rotation | `tools/genPatch.py` |
| `MiniSystemComms.cfg` | antenna ranges | `tools/genPatch.py` |
| `MiniSystemAeroFX.cfg` | re-entry effects at the higher speeds | `tools/genPatch.py` |
| `MiniSystemTerrain.cfg`, `MiniSystemOrbit.cfg` | terrain and orbit-view meshes at the new size | `tools/terrainScale.py` |
| `MiniSystemKerbin.cfg`, `Plugins/MiniSystemKerbin{Ground,Trees}.dll`, `PluginData/Kerbin/` | our own Kerbin: ground, colours, biomes, where which tree stands, distant woods, sea ice | `tools/kerbin/game/` (`notes/kerbin.md`, "In the game") |
| `Plugins/MiniSystemPlanetMotion.dll`, `PluginData/motion.bundle` | trees stay sharp in flight under DLSS and TAA, on every body | `tools/planetMotion/build.sh` (`notes/kerbin.md`, "Greens, woods, flight blur") |
| `Plugins/MiniSystemCloudAccum.dll`, `PluginData/cloudaccum.bundle` | volumetric clouds without stair-stepped edges in flight (our accumulation of the sparse rays, in place of Scatterer's) | `tools/cloudAccum/build.sh` (`notes/weather.md`, "Pixelation") |
| `MiniSystemKerbinLandClass.cfg` | stock's land classes no longer add their colour to our ground (white beaches) | by hand |
| `MiniSystemAir.cfg` | Kerbin's middle latitudes milder, so that stock's green land lies above freezing | `tools/kerbin/air.py cfg` |
| `MiniSystemMun.cfg`, `PluginData/Mun`, `MiniSystemMunGround.dll` | our own Mun instead of TPR's: ground, orbit maps, biomes, shadow on its night side | `tools/procMun.py`, `tools/munpqs/{export.py,plugin/build.sh,plugin/night/build.sh}` |
| `Plugins/MiniSystemGround.dll`, `PluginData/Ground/` | our own ground shader and grass on Kerbin (in flight, under 30 km), in place of Parallax's; without these three files Parallax's is back | `tools/ground/{pack,lines}.py`, `tools/ground/game/build.sh` (`notes/ground.md`) |
| `MiniSystemParallax.cfg`, `PluginData/Parallax` | orbit-view maps baked from that terrain | `tools/bake/` |
| `MiniSystemClouds.cfg`, `PluginData/Clouds` | painted cloud maps at stock kilometre scale (on Kerbin only until the live weather is ready, and in the main menu) | `tools/procClouds.py` |
| `MiniSystemScatterer.cfg` | atmosphere scattering at the new size | `tools/genScatterer.py` |
| `MiniSystemCloudHaze.cfg`, `Plugins/MiniSystemCloudHaze.dll` | white, not reddish, horizon clouds on Kerbin and Laythe | by hand; `tools/cloudHaze/build.sh` |
| `MiniSystemWeather.cfg`, `Plugins/MiniSystemWeather.dll`, `PluginData/Weather/` | live weather on Kerbin: low and high clouds, storms, rain, snow, mist, from a simulation that runs beside the game | cfg by hand; `tools/weather/game/build.sh`, `maps.py` (`notes/weather.md`) |
| `MiniSystem-Natural.cfg`, `Plugins/MiniSystemLight.dll` | the picture's look (a TUFX profile), and how far its exposure opens in air and in space | `tools/lighting/ab.py`, `tools/light/build.sh` (`notes/lighting.md`) |
| `HDSunflareCompat.cfg` | HD SunFlare next to TPR | by hand |

`PluginData` and `Plugins` are not in git: generate them first.

## Install

Needs TPR with `Scale = Quarter` in `GameData/TPR/Settings.cfg`. Copy `GameData/MiniSystem` into the game's `GameData`, then set the
save's ground-station range with the game closed: `python3 tools/setDsn.py SAVE_DIR`. Vessels already in flight keep their old orbits.

## Kerbin's weather

A small weather model (two layers of air, moisture, fronts, tropical storms) runs on a thread of its own and is saved with the game; clouds, rain, snow and mist
are drawn from it on the layers of EVE and StockVolumetricClouds, which must be installed. Settings with explanations are in `MiniSystemWeather.cfg`: `cover` makes the planet clearer
or cloudier, `enabled = false` brings the painted clouds back. How it works, commands, measurements: [`notes/weather.md`](notes/weather.md).

```
.venv/bin/python tools/weather/prep.py && .venv/bin/python tools/weather/game/maps.py   # its data files (needs our climate, tools/kerbin)
tools/weather/game/build.sh                                      # plugin, library and shader into GameData/MiniSystem, then a test of the library
```

## Change and check

```
python3 tools/genPatch.py                                        # every design factor is in tools/config.py
BASE=data/live/bodies_quarter.json python3 tools/check.py        # exit 0: every constraint holds
```

Update the delta-v map (a few minutes):

```
python3 tools/exportSim.py                                       # docs/bodies.json
node sim/precompute.mjs && node sim/precomputeGA.mjs             # docs/legs.json
node sim/precomputeMoons.mjs                                     # docs/moons.json
node sim/compare.mjs                                             # docs/compare.json
python3 -m http.server -d docs                                   # http://localhost:8000
```

Design rules and facts: [`notes/design.md`](notes/design.md). Clouds, atmosphere, terrain: [`notes/visuals.md`](notes/visuals.md). Kerbin's weather: [`notes/weather.md`](notes/weather.md). Our own procedural planets
(Kerbin and the Mun are in the mod): [`notes/procPlanets.md`](notes/procPlanets.md), [`notes/kerbin.md`](notes/kerbin.md), [`notes/mun.md`](notes/mun.md). Current state and open items: [`HANDOFF.md`](HANDOFF.md); history: [`notes/journal.md`](notes/journal.md).

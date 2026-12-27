# Visuals at x2.5: terrain, orbit maps, clouds, atmosphere, effects

How each visual layer is made, and what was learned making it. Read the section you are about to touch. Current state: `HANDOFF.md`. History: `journal.md`.

TPR's `Scale = Quarter` multiplies radii, but terrain heights on some bodies, cloud maps, scattering and effects keep stock values.
Everything here corrects that. Rule for all of it (user): **judge against the stock maps and against in-game screenshots at the same
physical scale**, not a map by eye.

## Terrain: `tools/terrainScale.py` -> `MiniSystemTerrain.cfg`, `MiniSystemOrbit.cfg`
- Vacuum bodies: a similarity transform (heights, offsets, craters, height windows x2.5).
- Kerbin, Eve, Duna, Laythe: noise frequencies x2.5 plus a small-scale `_MiniDetail` layer (`DETAIL` dict); Kerbin's amplitudes x0.85.
- Orbit meshes are rebuilt by Kopernicus from the PQS into `TPR/Cache/<Body>_mini.bin`: delete those after a terrain change.
- Relief measured against stock (max m / slope over 300 m / slope over 3 km):

  | | stock | x2.5 |
  |---|---|---|
  | Duna | 5860 / .150 / .091 | 6137 / .158 / .068 |
  | Eve | 3445 / .060 / .033 | 3450 / .056 / .028 |
  | Laythe | 3462 / .080 / .041 | 3626 / .061 / .026 |

  More amplitude on Duna overshoots the 300 m slope and barely moves the 3 km one. Laythe barely reacts (its layer acts on land only).
- kRPC `surface_height` is right only when the active vessel is at that body (height maps load on demand). Use `tools/mkOrbitSaves.py` +
  `tools/farm/scanAll.py`.

## Orbit-view maps (Parallax): `tools/bake/`
1. `MiniBake/MiniBake.cs` (build with `mcs` against `~/kspfarm/stockref`) samples every PQS in game. Copy the DLL and a `bake.txt`
   (`Body resolution` per line) into an instance's `GameData/MiniBake/`; raw files land in `PluginData/MiniBake/` (~50 s per body, at the
   space centre). Duna comes out flat there: bake it in flight at Duna (`bakeFlight.txt`, save `k_orb_Duna`).
2. `.venv/bin/python tools/bake/convert.py RAWDIR [Body..]` writes `PluginData/Parallax/*.dds` and `MiniSystemParallax.cfg`.
- Checked against TPR's own maps on unchanged bodies: height correlation 0.998-1.000. Bump maps are physical tangent-space normals; they are
  not high-passed against the mesh, so if large features look double-lit, high-pass the heights first.
- After a terrain change: delete `TPR/Cache/*_mini.bin`, re-bake, convert, reinstall.

### Relief shows twice from orbit (found 2026-12-24; fixed for the Mun only)
Parallax's scaled shader adds the height map to Kopernicus's orbit mesh (`TPR/Cache/*_mini.bin`) along the mesh's normals. That mesh already carries the heights, so they count twice, and at longitude 90
(the map's edge), where the normals of twin vertices differ, the surface splits open. Measured on the Mun: limb 379 px, 379.1 expected for double height, 367.7 for single.
Fix: `sphericalModel = True` in `ScaledVersion`, with a new `cacheFile`. Dres's, Tylo's and Minmus's meshes also carry relief and differing normals, so they should show the same; not looked at in game.

### Gloss: why airless bodies look like plastic (Parallax shader source on GitHub, 2026-12-23; result not seen in game)
- **Decided 2026-12-23: the Mun has no gloss, dark or pale** (user: "do what is realistic"). Real moon dust is matt everywhere: maria and highlands are both
  crushed to dust, which scatters light back towards the Sun and gives no highlight. Dark areas differ in colour only.
- `MATT` in `tools/bake/convert.py` writes `_SpecularIntensity 0` and `_EnvironmentMapFactor 0` into the Mun's `ShaderProperties`. That is the ground material;
  the orbit view inherits it, so both match. Other bodies keep Parallax's gloss, except Pol and Eeloo, which TPR sets to 0 from orbit.
- **The live game has the Deferred mod, so Parallax's deferred pass draws both views, orbit too (`Camera ScaledSpace`):**
  smoothness = `_SpecularPower`^0.215 x sqrt(1.73 x `_SpecularIntensity`) x ground texture's alpha; reflectance = `_SpecularIntensity` / pi. Parallax's Mun (15, 0.3)
  gave smoothness 1.29 x alpha and reflectance 0.095, about twice bare rock's. Alpha was not measured (the textures sit in a 2 GB bundle).
- **`_Hapke` does nothing with Deferred.** Only the forward pass uses it: colour map x lambert^`_Hapke` + highlight^`_SpecularPower` x `_SpecularIntensity` x alpha +
  sky reflection x `_EnvironmentMapFactor` x alpha. `renderBody.py` and `logs/procMun/shine.png` use that forward formula.
- The line that would mix in the colour map's alpha is commented out: **a roughness map for the orbit view is impossible with this shader.**
- The Mun's loose rocks have their own gloss (`_SpecularPower 80`, `_SpecularIntensity 0.08`), left alone.

## Clouds: `tools/procClouds.py` -> `MiniSystemClouds.cfg`, `PluginData/Clouds`
**Kerbin's clouds now come from the live weather (`notes/weather.md`)**; its painted maps show only until that is ready, in the main menu, or with `enabled = false`. The other bodies use the painted maps.

EVE stretches lon/lat maps over the sphere, so stock maps give structures 2.5x too wide. New maps keep stock kilometre sizes.

```
FORCE=1 .venv/bin/python tools/procClouds.py Kerbin Laythe Duna Eve Jool   # always name every installed body: it rewrites the whole cfg
PARAMS=k=v,.. .venv/bin/python tools/paintTest.py [MAP..]                  # preview at production size
```
No farm instance may run meanwhile (GPU memory). Nothing of the mods' textures goes into the repo (licensing): they are read at generation time.

- **Kerbin and Laythe base maps** (`cloudPaint.py`): stock was hand-painted from "painter tiles", cloud photos with a size in metres. A flow field
  sets the large structure and picks regimes (deck, closed cells, open cells, cumulus, streets); each is filled with its tiles at their metre size.
  Coverage, type, tops and storm cells come from the same fields, so they line up. Per-body tuning: `procClouds.PAINT_BODY`, `BLUR20`.
- **Everything without tiles** (`cloudBomb.py`): overlapping patches of the stock map itself at its km scale, chosen to follow the large-scale
  flow. Eve's colour and flow keep the stretched stock band with km-scale detail on top (`detail=150`).
- **Kept in place at stock km size**: Laythe's pyrocumulus plumes, Duna's big dust storm (`wx_pyro`).
- **Duna's `DustScattered` is our own** (`tools/dustStorms.py`, not stock's spots): a few Mars-like local storms (arc fronts, lumpy heads, streaked
  plumes) near the cap edges, plus small patches. Run it directly (`PREVIEW=dir`, `SEED=n`); `GROUPS` sets places and headings. EVE shows a map mirrored
  east-west (world lon = 282 - map lon at UT 16700), so the script mirrors its output. The raymarcher shows nothing below about 0.45 coverage, and a
  changed map needs a game restart.
- **Stock on purpose**: Duna's haze belt, polar fog and dust devils; `Eve_Clouds2C`; Jool's colour, `Jool_Layer1Type` and flow maps (gas-giant bands
  scale with the planet). Duna's storm flow map stays stock too (unknown format), so its vortices no longer sit exactly on the storm.
- **SDF maps**: changed coverage needs a matching `.sdf`, or the game culls new clouds. Format (`cloudBomb.sdf()`): 40-byte header (int32
  w, h, 0, 0, 9, 1), then uint16 at half resolution = 83300 x angle to the nearest cloud - 100. Ours are slightly low on purpose.
- **Checks**: total and zonal cover equal stock by construction (`checkZonal.py`); then std of block means at 10-400 km, and the size shares of
  connected cloud and clear blobs. A type map tied too strongly to coverage turns every puff into a tower.
- **Tall clouds (Kerbin)**: `checkTowers.py` compares count and width of tall clouds with stock. The type map sets cloud height, so fine texture in
  it makes thin columns ("too vertical"): stock's towers are ~10 km wide, ours were 1.4 km spikes, ten times as many. `TOP_KM`/`TOP_W` (storm
  layer) and `TYPE_KM` (low clouds) remove peaks narrower than 6 and 4 km. Storm towers per million km2
  398 -> 37 (stock 41), median width 1.4 -> 8.5 km (stock 10.7). Both layers had it: judge by screenshots, not one layer's numbers.
  Laythe's base type map uses the same code without this step (`TYPE_KM` has only Kerbin): not measured with this check, not changed.
- Volumetric clouds fade out above ~200 km (`scaledFadeStartAltitude`) and in map view; `renderGlobe.py` previews a whole planet.
- Rejected: Voronoi cells (uniform holes), pure noise (soft blobs), round clear holes.

## Atmosphere: `tools/genScatterer.py` -> `MiniSystemScatterer.cfg`
The ground horizon ray is sqrt(2.5) = 1.58x longer, so stock coefficients over-extinguish. Heights x1.5 and coefficients /1.9 on all five bodies:
zenith depth x0.79, horizon depth x1.02, limb 0.6x as thick relative to the radius. Clear sky at KSC noon (46,87,145), stock (55,100,157).
Rejected: heights x2.5 (limb as thick as stock), coefficients /3.2 alone (sky far too dark).

## Horizon clouds: `tools/cloudHaze/` -> `Plugins/MiniSystemCloudHaze.dll`, settings in `MiniSystemCloudHaze.cfg`
Kerbin's and Laythe's horizon clouds were peach at noon. Scatterer's cloud shader shows `sunlit * T_sun * T_view + skylight * T_view + inscatter`, where T is
extinction from `betaR`; on the long horizon ray it removes the blue. No config key reaches this for clouds alone, so the plugin (a Harmony postfix on
`SkyNode.UpdateEVECloudMaterials`) moves `betaR` towards a neutral value on the volumetric cloud materials of the bodies in the cfg only.
- It fades out for a low Sun (12-37 deg) and with camera altitude (20-70 km). `nearPath` compensates the cloud colour so near clouds don't shift.
- Measured with the game paused, off / on / off, KSC noon (red/blue ratio): horizon clouds 1.18 -> 1.00 (view east). Ground, near clouds and craft at
  noise level. No change at Sun 15 deg, nor from 150 km. Comparison: `logs/shots/cloudHazeNoon.png` (not in git).
- To tune: `TUNE=1 OUT=... tools/cloudHaze/build.sh` adds the farm command `kspfarm do NAME call CloudHaze.set strength=.. grey=..`. Put that build and a cfg
  in a separate GameData folder and take the release DLL and cfg out for the test. Never install a TUNE build in the live game.
- **Laythe** (strength 0.8, nearPath 2000): same blue-heavy `betaR`, same peach. Horizon clouds 1.05 -> 1.00 from 8 km, 1.02 -> 1.00 from 1.5 km; near
  clouds 0.991 -> 0.992; Sun at 10 deg and the 150 km view at noise level. Comparison: `logs/shots/cloudHazeLaythe.png` (not in git).
- **Eve, Duna, Jool: left out on purpose** (2026-12-22, compared with a stock-size game, TPR `Scale = Stock` without MiniSystem). Eve's orange horizon under
  the clouds is stock's own look (stronger there), and the fix greys its purple clouds. Duna's far dust goes slightly paler, not redder, and the fix makes
  it more orange; its cirrus does not change at all. Jool's greyish cloud rim is in stock too.
- Another body: add a `MINISYSTEM_CLOUD_HAZE` node. Test tools in `tools/cloudHaze/`: `mkSaves.py` (a probe hanging at any altitude, `STOCK=1` for a
  stock-size game; Duna's planet-wide dust: `UT=2000000`), `abShots.py` (off / on / off shots, paused).
- To read a shader: the bundles in `Scatterer/shaders/scatterershaders-opengl` hold plain GLSL (UnityPy + lz4). Scatterer replaces EVE's cloud
  shaders with its `Scatterer-EVE/*` ones. `~/.dotnet/tools/ilspycmd` decompiles the plugins (`monodis` crashes on them).

## Re-entry effects: `MiniSystemAeroFX.cfg` (from `genPatch.py`)
Orbital speed is x1.58, so the stock `aeroFX` Mach thresholds are x1.58 (2.5/3.75 -> 3.95/5.93) and the density scalars x 2.5^-1.75. Firefly
reads stock's effect strength, so it follows; its own `strength_base` changes how strong the plasma is, not when it starts.

## Sun flare: `HDSunflareCompat.cfg`
HD SunFlare 2.0 (yellow) is installed unmodified in the live game. Never copy its files or config into this repo (licensing). The cfg only removes TPR's
duplicate Sun material and coronas. The flare needs no scaling: Scatterer keys it on distance in Sun radii.

# HANDOFF — read this first, rewrite it last

## 2026-12-20 latest: PROCEDURAL CLOUDS FOR ALL FIVE ATMOSPHERE BODIES (Kerbin, Laythe, Duna, Eve, Jool), INSTALLED in the live game, checked in game against stock (user has not looked at Duna/Eve/Jool yet)
- History today: the Voronoi/puff cascade (cf9393c) gave uniform holes and spots in game; dropping the cells (9daab2b) gave huge soft blobs. Both were judged by eye on the map alone. Lesson (user): compare with the stock maps AND in-game screenshots at the same physical scale before handing over.
- **Why stock looks right:** SVC's Kerbin base map was hand-painted from "painter tiles" (`StockVolumetricClouds/.../Kerbin/PainterTiles/*.png`, real cloud textures with a `size` in metres, listed in TPR `Configs/VolumetricClouds.cfg` painterTiles). Fixed metre sizes, so they paint the x2.5 planet unchanged.
- **Now:** `tools/cloudPaint.py` (CUDA): synoptic flow latent + meso fbm -> D0; regimes from D0 + slow noise (stratiform deck / closed cells / open cells / cumulus field / streets); each regime filled with its painter tiles at their metre size (CumulusField, OpenCells have no size in the cfg: 120 / 150 km, guessed), triplanar on the flow-back-traced position, two offset/rotated copies cross-faded against tile repeat. Channels: base ordering, type, D0, cumulonimbus-top ordering (compact storm complexes), two storm-cell layers (round blobs, for `Weather1/2`). Tiles are read from the game install at generation time; nothing of them is in the repo (licensing). `tools/cloudCascade.py` is kept only for its CUDA helpers.
  `procClouds.paint_field` computes the fields once per body and size (body-fixed seed, so coverage, type and top line up; they did NOT before); kinds `wx_cov`, `wxpng`, `wx_top`, `wx_type` (base: `type + 0.3 (D0-0.5) + 0.18 cov`; top: top field), new `wx_cell` for KerbinWeather1/2 Coverage/Type. Then ZonalRef as before.
- **Checks** (scratch scripts, not kept; easy to redo): (1) `cmp.py`: stock crop vs generated crop of the same km (generated angular width / 2.5) at whole-map, 1/5, 1/20, 1/80. (2) `scales.py`: std of block means vs block size in km (|lat|<45): stock 57.5 49.8 40.2 29.5 14.6 at 10/25/60/150/400 km, generated 54.9 48.1 40.8 30.0 18.5 (before this tuning 63.6 61.0 57.5 50.3 33.6 = the "splotchy" maps). Top layer: stock 63.1 58.6 50.1 35.0 14.9, gen 63.5 60.4 52.7 38.1 21.8. (3) `checkZonal.py Kerbin`: zonal means equal stock; corr(cov,type) base -0.19 (stock -0.15), top 0.32 (0.22).
  (4) In game, kscale1: x2.5 with the maps vs the stock reference (same instance, TPR `Scale = Stock`, MiniSystem symlink moved out, then restored). Equatorial orbit saves `c_orb{150000,30000,12000}` (x2.5), `c0_orb*` (stock radius), `c_orb30000_m{1.2,2.6,4.4}` (other longitudes; 2.6/4.4 are at night), plus `qs_prop_noon` at KSC. Generated now shows cumulus fields, decks and natural cumulus over KSC like stock. Side by side: `cloudCompare.png` (repo root, untracked).
- **Farm traps:** kscale0 is a x2 Kerbin test (radius 1.2 Mm), not stock size. After `kspfarm start` wait for `[EVE CloudsManager]: Loading body Kerbin` in KSP.log before `do load`; loading earlier aborts KSPTextureLoader ("Blocking on a texture handle while a scene switch is pending") and the game shows NO clouds. `kspfarm wait` never reports ready on kscale (kRPC UI exception); poll `kspfarm do NAME status` instead. The GPU runs out of memory for generation while an instance runs.
- **Second pass (same day, user: "clusters isolated and vertical; is total cover comparable?").** Total cover equals stock by construction (ZonalRef: area mean 0.318 both; cloudy >0.5 0.27 vs 0.29). Measured at a matched 2.3 km grid (|lat|<40): connected-blob size shares of cloud (cov>0.3) and of clear sky (cov<0.06), and type percentiles inside cloud. Before: 26 % of cloud in blobs <100 km2 (stock 12 %), in-cloud type median 0.16 (stock 0.05) = every puff a tower, from the `+0.18 cov` type term. Fixes: base type `+0.06 cov`; base coverage ordering `o0 + blur4km + 0.7 blur20km` (`procClouds.cascade_map`); `slope 0.09, deck0 0.6, deck1 0.7`; top type `z(top) + 1.5 z(base cov)` (in-cloud p75 0.01 vs stock 0, was 0.09). Now cloud <1e2/<1e3 km2 shares 0.10/0.24 (stock 0.12/0.27), clear 0.05/0.16 (0.05/0.11), block std 59.7 52.9 44.0 30.0 17.8 (stock 57.5 49.8 40.2 29.5 14.6): the price of coherent clear sky is a little more 10-60 km contrast. Tried and dropped: round clear "holes" (fragmented the clear sky more). Remaining visible difference at matched km: stock's gaps inside cumulus fields are thin grey cover, ours more often fully clear.
- **Laythe (2026-12-20, installed in the live game with Kerbin).** Its TPR base map was painted from the same Kerbin painter tiles, so `cloudPaint` paints it too, at Laythe's radius (`cloudPaint.body_kw`: tiles at their metres, every noise at Kerbin's km); per body `procClouds.PAINT_BODY` (Laythe deck0 0.63, deck1 0.75) and `BLUR20` (Kerbin 0.7, Laythe 0.3), tuned like Kerbin: base std 58.5 50.6 41.6 29.6 vs stock 56.3 48.7 39.0 26.2 (10/25/60/150 km), blob shares 0.11/0.27 vs 0.13/0.30. Weather1/2 = `wx_cell` (std equal to stock). SPVE rain overcast `Laythe_Rain3` (+ its type, same patches via `steer`) and `Laythe_Fog` have no tiles: new `tools/cloudBomb.py` patches the stock map itself onto the big sphere at its km scale (350 km patches, north up, same latitude, soft wavy seams; each patch picks, of 24 random stock spots, the one whose 175 km low-pass best matches the flow latent there, so large-scale structure follows the latent). Std rain 66.1 58.5 50.4 40.7 vs stock 65.4 57.9 49.1 40.7; fog 59.0 51.4 39.4 26.1 vs 58.0 50.6 39.7 25.0; both weaker at 400 km (31 vs 39 rain). Pyrocumulus (`wx_pyro`): 12 plumes stay at their stock lat/lon, shrunk to stock km (coverage, type and far-view map share windows; the far view's black boxes are alpha 0). In game (`laytheCompare.png`, untracked; saves `lc_*` x2.5 and `lc0_*` stock radius in kscale1, MNA 3.2/4.8 are daylit) generated looks like stock: broken/overcast stratocumulus over a grey-brown murk. The murk is stock too (SPVE `Laythe-fog`, colour 60,60,60, plus Scatterer), present in the stock-scale run. `cloudBomb` is the tool for Duna/Eve/Jool next (no painter tiles there). SPVE's `Laythe-rain-1` points at `Laythe_Rain_Type`, which does not exist in SPVE: left alone.
- **Duna, Eve, Jool (2026-12-20, installed).** Layer inventory from the live `ModuleManager.ConfigCache` (parse EVE_CLOUDS OBJECTs; every layer reads coverage/type from R, `ALPHAMAP_R`). Per map (`cloudMaps.py`):
  - Noise-like maps -> `cloudBomb` patchwork at stock km, `self`-steered (steering = the stock map's own stretched large scale): Eve `EveCoverage`, `PerlinPillars` (= `EvePerlinPillars`, also Jool's underworld type; any map at 1/SIZE of the stock angular scale suits every body), SPVE `Noise`/`Noise2`; Duna `DustScatteredCoverage`, `DunaCirrus`; Jool `Layer0Type`. Spacing ~1/10 of the stock circumference.
  - Eve colour / flow (`Eve_Clouds1`, `Eve_Clouds2`, `Eve_Flow`): `detail=150` mode: stock stretched below 150 km (keeps the chevron band) + stock detail patched at its km size, variance-preserving blend (`vp`), amplitude scaled to the stretched stock's local detail envelope (else washed-out detail and grey streaks past the band edge). Clouds2 colour under Clouds2C's polar clearings is filled first (`fill`), else dark petals. Clouds2 and the flow share patches (`steer`).
  - Duna big dust storm cov/type: kept in place at stock km size (`wx_pyro` + `stamp`, 42 components shrunk x0.4). Its `.truecolor` flow map (unknown format) stays stock, so the storm's vortices no longer sit on it exactly.
  - Stock on purpose: Duna_Dust haze belt, polar fog, dust devils (planet-scale or localized); Eve_Clouds2C (solid except planet-scale polar holes); Jool_Clouds colour, Jool_Layer1Type (a grey copy of the colour map, must line up), Jool flows (gas-giant bands/vortices scale with the planet). Duna-Cirrus / Duna-Global-Dust use Kerbin's base maps, already right (Kerbin's new map has the angular scale Duna needs).
  - **SDF maps** (`.sdf`: 40-byte header int32 w,h,0,0,9,1 + uint16 at half the coverage res; value = 83 300 x great-circle angle to the nearest cloud - ~100, so the game multiplies by radius). Bombed coverage with a stale SDF would be culled, so `cloudBomb.sdf()` (spherical jump flood, max-pooled, x0.9 - 300, never above stock: checked against all stock SDFs, corr 0.995-1.0) writes `<Map>SDF.sdf` and the cfg repoints `sdfMap`. EVE has its own `SDFGenerate` shader (not used).
  - Checks: per-scale std at 1/100..0.4 R_stock matches stock on every map within ~10 % except the largest scale (higher, by design: stretched layout). In game (kscale1, x2.5 vs `Scale = Stock` ref, saves `g{Body}_{alt}_d` / `g0{Body}_{alt}_d`, daylight MNA): Eve overcast deck and horizons alike (x2.5 a bit whiter, Sun higher); Duna dust puffs same apparent size and drawn at new places (SDF works); Jool cloud-top texture same km scale. Not seen in game: Duna's storm close up (map-checked only), map view (screenshots came out black).
- Regenerate + install: `FORCE=1 .venv/bin/python tools/procClouds.py Kerbin Laythe Duna Eve Jool` (writes `MiniSystemClouds.cfg` for the bodies named: always name every installed body), copy `MiniSystemClouds.cfg` and `PluginData/Clouds/{Kerbin,Laythe,Duna,Eve,Jool}*` (incl. `*SDF.sdf`) into `~/KSP-Retooled/GameData/MiniSystem`. Preview at production size: `.venv/bin/python tools/paintTest.py [MAP..]` with `PARAMS=k=v,..` (cloudPaint.params). Uninstall: delete the live `MiniSystemClouds.cfg`.
- Not done: no PressureSystem (cyclone) stamps; Duna storm flow map not moved with the shrunk storm; Eve top-down slightly whiter than stock (unconfirmed, light differed). The horizon-tan Scatterer item below can now be judged on cumulus (KSC noon shots show no obvious tan).

## 2026-12-20: SCATTERER on the 2.5x planets, INSTALLED in the live game (horizon clouds still a little tan, user to judge)
- Problem: TPR's Quarter scale makes R x2.5 but keeps stock Scatterer heights and coefficients; the ground horizon ray is x1.58 longer (optical depth ~ beta*sqrt(2 pi R H)) so horizon clouds went tan at noon.
- Now: `tools/genScatterer.py` -> `MiniSystemScatterer.cfg` (`@Scatterer_atmosphere:LAST[MiniSystem]`, absolute values from TPR's `Scatterer.cfg`): HR/HM/ozone heights x1.5 (`SCAT_KH`), m_betaR/BETA_MSca/ozoneAbsorption /1.9 (`SCAT_KB`) for Kerbin, Duna, Eve, Jool, Laythe. Zenith depth x0.79, horizon depth x1.02 of stock, limb 0.6x as thick (relative) as stock.
- Measured on farm kscale1 (save `qs_prop_noon`, KSC, Sun 79 deg, free camera pitch 2, headings 0/90/180; scripts in the scratchpad, not kept): camera-matched STOCK reference = kscale1 with TPR `Scale = Stock` and MiniSystem unlinked (kRPC 0.5 on live0 never answered). Clear sky (clouds removed): stock (55,100,157); stock coefficients at 2.5x (56,102,158); coefficients /3.2 (20,45,95, far too dark); final (46,87,145). Horizon-band R/B in overcast (clouds on): unfixed 1.152, heights x2.5 + beta/2.5 1.080 (limb stock-thick, rejected), beta/3.2 1.074, final 1.102. Orbit limb at 150 km is thin and blue.
- Dead ends (no visible effect on horizon clouds): extinctionTint, extinctionThickness, cloudScatteringMultiplier, noonSunlightExtinctionStrength, Mie-only cuts. RSS (`~/kspfarm/rssro/game/GameData/Sol-Visuals/Configs/03_Earth-System/03_Earth/Earth-ScattererAtmosphere.cfg`) keeps real heights (HR 8.5) and zenith depth beta*H ~ Kerbin's, beta x0.39, extinctionTint 0.
- Not checked: Eve/Duna/Laythe/Jool skies, dusk/dawn, the tan in clear weather with clouds (the test deck was overcast; stock-scale weather differs). If it is still too tan: try SCAT_KH 2.0 SCAT_KB 2.2 (limb thicker) or look at how the cloud shader takes its colour (StockVolumetricClouds / Scatterer cloud integration).
- kscale1 was left as before (Scale = Quarter, MiniSystem linked, clouds on).
- **Open, for the procedural-clouds session (user, 2026-12-20):** the remaining tan horizon cannot be judged until cloud scale is fixed. With clouds removed the 2.5x sky matches stock; with the stretched stock maps KSC sits under one uniform overcast deck at every time I sampled (noon, +3000 s, +7000 s), so no camera/weather-matched comparison with stock cumulus exists. Re-test the horizon clouds after new maps (`tools/procClouds.py Kerbin`, `tools/cloudMaps.write_cfg(['Kerbin'])`, see the 2026-12-19 clouds entry). If tan persists on cumulus, look at the raymarcher's fixed distances (`baseStepSize 75`, `maxStepSize 1500`, `lightMarchDistance 1200`, `skylightTintMultiplier 0.7` in StockVolumetricClouds `Clouds/clouds.cfg`), tuned for a 600 km planet.

## 2026-12-19 latest: PARALLAX ORBIT MAPS RE-BAKED from the current PQS, INSTALLED in the live game (not looked at in game by the user)
- TPR's Parallax scaled maps (`TPR/Configs/NewParallaxConfigs/Plugindata/<Body>_{Color,Height,Bump}.dds`) were baked from TPR's terrain, so they no longer matched our terrain retune. All 15 bodies re-baked.
- **Pipeline** (`tools/bake/`): `MiniBake/MiniBake.cs` (KSPAddon, builds with `mcs` against `~/kspfarm/stockref` Managed dlls; copy `MiniBake.dll` + `bake.txt` ("Body res" per line) into an instance's `GameData/MiniBake/`) samples every PQS like Kittopia's PlanetTextureExporter (4096x2048, Kerbin 8192 wide) and writes raw `PluginData/MiniBake/<Body>.{h32,rgba,json}` in the SpaceCentre scene (~50 s/body). **A body's on-demand height maps load only with a vessel at that body**: Duna came out flat from the space centre; rebake it in the Flight scene (`bakeFlight.txt`, load `k_orb_Duna` with `kspfarm do kscale1 load default/k_orb_Duna scene=flight`). Eve, Kerbin, Laythe and the vacuum bodies were fine (Eve identical in both scenes).
  `.venv/bin/python tools/bake/convert.py RAWDIR [Body..]` -> `GameData/MiniSystem/PluginData/Parallax/*.dds` (git-ignored, 449 MB, DXT1/DXT5 colour, L8/L16 height, DXT5 bump, full mip chains; etcpak) + `MiniSystemParallax.cfg` (`@ParallaxTerrain:LAST[MiniSystem]`, `%_ColorMap/_HeightMap/_BumpMap` paths and measured min/maxTerrainAltitude).
- Validated against TPR's own maps on the bodies we did not change (Gilly, Bop, Pol): height corr 0.998-1.000, colour RMSE ~2.5 (compression only). Row order is the raw order (no flip). Bump maps are PHYSICAL tangent-space normals (convert.py `normals()`: slope = central difference over its true ground distance incl. cos(lat); Kittopia/TPR used one pixel instead of two and ignored cos(lat), hence TPR's maps looked x2 too steep before its own per-body fudge). All 15 bodies have one (Moho/Tylo too). Not high-passed against the scaled mesh, so large features may be double-lit; if lighting looks too harsh, high-pass the heights first. Minmus checked on kscale1 in map view.
- Duna on farm kscale1 in map view looks sane (craters, relief). Other bodies not looked at. Raw bakes are in `~/kspfarm/minisystem/kscale1/PluginData/MiniBake/`; kscale1's `GameData/MiniBake/` holds the plugin (`disabled.txt` = the all-body list; rename to `bake.txt` to rerun).
- After any terrain change: delete `TPR/Cache/*_mini.bin`, rebake (all bodies ~12 min), convert, copy `MiniSystemParallax.cfg` and `PluginData/Parallax` into the live game.

## 2026-12-19 final: CLOUDS = STOCK MAPS STRETCHED (user's decision: replacement maps not worth it)
- **No cloud cfg is installed or in the repo** (`MiniSystemClouds.cfg` removed from repo and live game, live `PluginData/Clouds` deleted; the Eve-tiled textures are gone too). All atmosphere bodies use TPR/SVC/SPVE's stock lon/lat maps stretched over the x2.5 sphere, so cloud structures are 2.5x too wide. Accepted.
- Kept for reuse, unused: GPU generator `tools/procClouds.py` (+ `gpuKernels.py`, `procWeather.py`, `cloudMaps.py` MAPS/`write_cfg`), checks `checkScale.py` / `checkZonal.py` / `checkSphere.py`, `renderGlobe.py`; venv `.venv` (cupy-cuda13x, gitignored). `.venv/bin/python tools/procClouds.py [Body]` makes all 37 maps in ~80 s into git-ignored `GameData/MiniSystem/PluginData/Clouds/`; then `write_cfg` writes the cfg. State when abandoned: sizes within 0.8-1.25x of stock, zonal climatology equals stock (ZonalRef), looked realistic from orbit/low altitude on kscale1 but plainer than stock from a distance (weak cyclones/fronts, uniform speckle). Ideas if resumed: stronger vortices, defined fronts, solid masses in storm tracks; an Earth-style ITCZ (stock has none); SPVE storm maps (hurricanes, supercell, tornado, Laythe rain) were never regenerated.
- Volumetric clouds fade out above ~200-260 km (`scaledFadeStartAltitude`) and in map view, so whole-planet views need the 2D layer: only previews (`renderGlobe.py`) can show it.
- kscale1 workflow: `kspfarm start kscale1 --no-wait`, `kspfarm do kscale1 load default/NAME scene=flight`, free camera through a kRPC 0.9 client (venv with `pip install krpc`, port 50220): `cam.mode=free; cam.distance` (large values are clamped); orbit saves with INC/MNA edited for latitude. live0 is OLD (TPR Stock): don't use.

## 2026-12-19 newest: SYSTEM x2.5 (user), INSTALLED in the live game, Not looked at in game by the user yet
- **How**: TPR `Scale = Quarter` (set in the game's `GameData/TPR/Settings.cfg`, was Stock): radius, GM, every SMA, Kerbol x2.5, SOIs conformal, atmosphere depth NOT scaled. `config.SIZE = 2.5`; F, G, H unchanged (relative to the Quarter
  dump `data/live/bodies_quarter.json`, which `genPatch.py` now uses for the only block; the `!TPR` block is gone). `MINMUS_PERI` and vacuum `layout.PEAKS` x SIZE. `check.py` ALL OK (`BASE=data/live/bodies_quarter.json`), verified on a farm instance, 0 mismatches.
- **Terrain** (`tools/terrainScale.py` -> `MiniSystemTerrain.cfg` + `MiniSystemOrbit.cfg`): vacuum bodies similarity x2.5 (deformity/offset/crater/height windows). Eve/Duna/Laythe/Kerbin: noise frequencies x2.5 + a small-scale `_MiniDetail` layer (`DETAIL`
  dict; Kerbin also amplitudes x0.85). Orbit meshes: every PQS body gets `%cacheFile = TPR/Cache/<Body>_mini.bin` + `exportMesh` so Kopernicus rebuilds them from the PQS (verified: 15 files written on first boot; delete them after a terrain change).
- **Measuring**: `kRPC surface_height` is only right when the active vessel is at that body (maps load on demand; Duna was scanned as flat 434 m, really 5860 m). `tools/mkOrbitSaves.py` + `tools/farm/scanAll.py PORT STEP OUT [Body..]` do it (INST env = instance).
  Real stock baselines (`relief_stock_real`): Duna max 5860, slope300 .150, slope3k .091; Eve 3445/.060/.033; Laythe 3462/.080/.041; Mun 8073. Result at 2.5x: Duna 6137/.158/.068, Laythe 3626/.061/.026 (still low), Eve 3450/.056/.028, Kerbin peak 12.4 km, slopes ~stock,
  highlands a bit large. More amplitude on Duna overshoots slope300 and barely moves slope3k; Laythe barely reacts (its detail layer only acts on land).
- **Re-entry FX (Firefly + stock)**: `MiniSystemAeroFX.cfg` (generated) patches `@PHYSICSGLOBALS` (MM writes `GameData/ModuleManager.Physics`, verified active on mini0 2026-12-20): `aeroFXStartThermalFX`/`FullThermalFX` x sqrt(2.5) (Mach 2.5/3.75 -> 3.95/5.93), `aeroFXDensityScalar1/2` x 2.5^-1.75 (FxScalar ~ density*v^3.5). Firefly has no speed input of its own: its strength is stock AerodynamicsFX's `state`/`FxScalar` x `strength_base` (decompiled); the old `MiniSystemFirefly.cfg` (strength_base/particle_threshold x1.58) made plasma stronger, not later (user saw plasma at Mach 3); removed from repo and live. Deployed live, not yet seen in game.
- **Install state**: `GameData/MiniSystem` (copy of repo folder), `DisabledMods/{KerbinScale2Test,MiniSystem.f002.old,BoulderCo}`; backup of saves + old Settings: `backups/pre-2p5-20261219/`. Existing saves with vessels in flight will be wrong (SMA x2.5); KSC start is fine.
- **NEXT PRIORITIES (user, 2026-12-19), in order**:
  1. **Clouds**: DECIDED, stock maps stretched (see entry above); nothing to do. (Old text:) StockVolumetricClouds `Clouds/clouds.cfg` (Eve-clouds1 ~l.1648, Eve-clouds2 ~l.1766) and SPVE `Planets/Eve.cfg` (Eve-global-storm etc.): global coverage/type maps wrap the 2.5x sphere so structures come out super wide; no tiling key
     found (only absolute-metre `baseNoiseTiling`, painterTiles `size`, SDF maps). Needs orbit screenshots (orbit saves: `tools/mkOrbitSaves.py`, `kspfarm do NAME screenshot`; the probe dialog "crashed into Kerbin" is harmless).
  2. **Scatterer**: CHECKED 2026-12-20, nothing to change. The atmo/ocean cfgs (TPR's own `TPR/Configs/Scatterer.cfg` overrides) hold no absolute radius or height keys (Scatterer reads radius and atmosphere depth from the body; HR/HM are scale heights of the unscaled 70 km atmosphere, which is proportionally thinner on the 2.5x planet, user: fine); TPR Quarter already x2.5s load/unload distances for Eve, Kerbin, Duna, Jool, Laythe. Ocean `alphaRadius`/wave altitude are local-scale.
  3. **DSN / CommNet**: re-check at 2.5x (`MiniSystemComms.cfg` generated from F/H; DSN levels via `tools/setDsn.py SAVE_DIR`, DSNModifier = F, game closed; never measured in flight).
- **Also open**: Laythe/Duna slope3k tuning, dvAll/eclipses/docs not regenerated for 2.5x, krpcLab farm still F=0.2.
- Farm: kspfarm's GPU reserve lowered 2 -> 1 GB (kspfarm-cli commit 6d5424b); its unit tests hang here (not investigated).

## 2026-12-03 newest: F=0.02, Gilly + Minmus are NEAR BODIES (Sun orbit at Eve's / Kerbin's SMA), Mun x0.48 (user) -- check ALL OK both datasets, INSTALLED in the live game 2026-12-03 (cfgs copied, saves/default DSNModifier 0.02), NOT verified on mini0, not looked at in game
- Backup of the previous live install + save: `backups/before-near-install-2026-12-03/`. mini0 boots failed 4x: NVIDIA kernel module 620.73.04 loaded vs userspace 620.85 (kernel 7.3.6 running, 7.3.7 installed): REBOOT, then `kspfarm run mini0 --shared -- bash <script>` (dump + `BASE=data/live/bodies.json tools/verify.py`). The live game will not start either until the reboot.
- `NEAR` in config.py -> `layout.near()`: Gilly e .073, tilt 6.3 deg, 25-27 Mm round Eve, dv 1425 from Eve's low orbit (stock moon 1476); Minmus e .065, tilt 6.3, 34-36 Mm round Kerbin, dv 1085 (stock 1079).
  Relative orbit is a near-circle (tilt ~ 1.5 e rad). `sim/nearTune.mjs HOME KID e,e,..` redoes the search. genPatch writes `%referenceBody = Sun` + elements; SOI comes from the game (Gilly 30.3 km vs floor 28.9, so it needs F >= ~0.019).
  check.py got near-body rows (distance to home planet over a year, MOID to other planets); verify.py checks them; exportSim leaves them out of docs/bodies.json (the browser tool does not show Gilly/Minmus).
- Mun x0.48 (5.76 Mm, reach slack 1.03): LKO->Mun 1040 aligned (stock 1134), 1547 with the full plane change, ~1370 westward launch (estimate). Minmus no longer orbits it. eclipses.py not re-run for the closer Mun.
- Routed planet pairs: closest Duna-Jool +74 m/s over unpatched, Eve-Jool +658; no planet pair cheaper. F 0.02 (was 0.02042), boost 1.2. Jool moon tilts from the entry below are included.

## 2026-12-03 latest: Jool moon tilts (`MOON_TILT`, user: moon-to-moon hops dearer, moons stay at H=0.5) -- check ALL OK, patch + docs regenerated, NOT verified on mini0, NOT installed
- Laythe 28/158, Vall 18/207, Tylo 28/321, Pol 33/64 (prograde-frame inc/LAN; retro moons flipped in layout.py), Bop stock. Every Jool-moon hop now >= 1.15x stock (best multi-burn; Laythe-Tylo was 0.88 direct).
  Jool->moon arrival unchanged (no surface plane). Found by random search on engine.js direct costs. `sim/precomputeMoonPairs.mjs` recomputes only the moon-pair legs (keeps planet legs and 'ga'); then `precomputeMoons.mjs`, `compare.mjs`.
- Discussed, NOT applied (F=0.02042, boost 1.2 still current): boost 1.3 + F 0.0115 + Mun x0.3 would pass check.py if Gilly and Minmus become heliocentric near-parent objects (same SMA, e~0.06, 4-8 deg tilt to parent: dv ~1200-1330, loop 9-33 Mm); Moho can move inward (x0.7-0.8, 1.6-2x flux);
  Jool inner moons at full stock SMA would restore stock Jool->moon dv but Bop/Pol cannot (reach). Mun at x0.3 costs ~911 m/s coplanar (stock 1134, today 1010).

## 2026-12-03 newest: F=0.02042, SUN_BOOST=1.2 (user: lower orbital speeds, then shrink back to the old SOI size) -- check ALL OK, regenerated, NOT verified on mini0, NOT installed
- Planet SOI ~ F^0.6 * BOOST^-0.4 kept at the F=0.0237/1.5 value (F = F0*(BOOST/1.5)^(2/3)); BOOST 1.2 is the value where every planet pair stays above unpatched
  (direct + flyby; closest Duna-Jool +76 m/s, Eve-Jool +662). Heliocentric speeds x1.10 of stock (were x1.22), year ~3.7 % shorter (~171.7 ks), orbits 14 % smaller.
  Binding rows unchanged (Gilly in Eve 1.001). `tools/scaleTry.py BOOST [F]` + `sim/directGap.mjs` rebuild/probe a try system. Needs: DSNModifier = F on install (`tools/setDsn.py`), mini0 verify, old-save check.
  CLAUDE.md "Current design" numbers (F=0.0237, G=1.5F) are history until rewritten.

## 2026-12-03 later: direct moon intercept across systems (`X.moonExit`, `sim/precomputeMoons.mjs` -> `docs/moons*.json`; edges "direct" in app.js/compare.mjs)
- Moon endpoints no longer stop in the parent's low orbit; moon's real (retrograde, inclined) velocity used. Result: only 7 body pairs cheaper than unpatched, all inside one system
  (Jool-Laythe/Vall/Tylo/Bop, Laythe-Tylo, Kerbin-Mun, Duna-Ike). Same-system parent-moon legs still assume a free parking plane (`parentMoon`). Minmus (orbits Mun) gets no direct leg.

## 2026-12-03 earlier: bigger tilts (user: Eeloo ~45 deg as a Pluto analogue, everything else reads flat) -- check.py ALL OK, patch + docs regenerated, NOT verified on mini0, NOT installed
- `tools/tiltPlanes.py 10 Moho=30 Eve=25 Dres=15 Duna=12 Jool=10 Eeloo=45` (per-planet caps now accepted) -> `data/tilt.json`. Previous 10 deg file: `git show HEAD:data/tilt.json`.
  Relative inclination inside groups now min 15 deg, mean 36. Tightest new row: Dres-Jool 2.59 SOI sums (limit 2).
- `docs/` has an unpatched-TPR comparison (`bodies-stock.json`, `legs-stock.json`, `tools/exportStock.py`, `sim/compare.mjs`, selector on the matrix). `sim/precompute*.mjs` take `bodies legs` file args.
  Routed dv, direct + assists: Kerbin-Duna 7500 (stock 1660), Duna-Eeloo 3440, Duna-Jool 4530, Dres-Moho 7770 (4930). Next: `kspfarm rebuild mini0`, dump, `BASE=data/live/bodies.json tools/verify.py`, install.

## 2026-12-02 newest: planet tilts (user: within-group transfers harder, <= 10 deg) -- verified on mini0 (0 mismatches, TPR block), INSTALLED in the live game, not looked at in game
- `PLANET_TILT` in config.py (from `data/tilt.json`, `tools/tiltPlanes.py 10`), applied in `layout.oriented()`; LAN + argpe kept. genPatch writes angles for tilted planets too (it first wrote them only for retrograde ones; verify caught Moho/Dres).
  Moho, Dres, Eve, Duna, Jool, Eeloo at 10 deg, spread LANs, Kerbin 0. Mean within-group relative inclination 4.9 -> 15.1 deg, min 10 (groups: Moho/Kerbin/Dres, Eve/Duna/Jool/Eeloo).
  Extra heliocentric dv (model, combined burn at apoapsis): Eve-Duna +1540, Jool-Eeloo +1030, Duna-Jool +340, others 80-230 m/s in a good window; ~1.5x typical.
- Includes the retrograde planets (same 12-02 install; they were also unverified before). Verified with `BASE=data/live/bodies.json` on mini0 (dump `data/patched/tilt-mini0.json`). The `!TPR`-less stock block is untested.
- Backup of the previous live install: `backups/before-tilt-install/`. krpcLab farm still F=0.2. Not rerun: eclipses.py, dvAll.py (not tilt/retro-aware).
- Tightest new row: Dres-Jool orbits 2.56 SOI sums (limit 2).

## 2026-12-02 CURRENT: Eve, Duna, Jool, Eeloo retrograde (user), generated, check ALL OK, NOT verified in game, NOT deployed
- `RETRO_PLANETS` in config.py, `layout.oriented()`, genPatch/verify/check/eclipses updated. Eeloo flipped with Jool (Jool alone hits Eeloo).
- Also `RETRO_MOONS` = Laythe, Tylo, Pol (alternating, user); layout.py/genPatch/verify write argpe for them.
- Next: `kspfarm rebuild mini0`, dump, `BASE=... tools/verify.py`; then copy to live game + krpcLab. Saves keep vessels' orbits: expect nothing
  in a planet SOI at install. `dvAll.py` is not retro-aware (retro dv figures in CLAUDE.md are estimates). Saves/DSNModifier unchanged.

## 2026-12-01 later: `tools/farm/mkfarm.sh` replaced by `tools/farm/mini0.toml`
- `kspfarm rebuild mini0` repeats it. mini0 rebuilt (rc35): Mun SMA 5.04 Mm, MiniSystem linked from this repo.
  live0 untouched (adopted by hand). `saves/test` of mini0 is not part of the recipe.

## 2026-12-01: farm launching moved to the `kspfarm` CLI
- `tools/farm/{start,stop,run}.sh` removed (copies in `backups/farm-scripts-2026-12-01/`). Use
  `kspfarm start|stop mini0|live0`; logs: `kspfarm logs mini0`. `mkfarm.sh` registers mini0.
- Farm rebuilt on Retooled rc34. The rebuild first failed in `mkfarm.sh`: krpcLab clones had no `saves/default`
  (fixed in krpcLab). mini0 was rebuilt by hand and its `saves/test` copied back from `~/kspfarm/.prev/1.13.0-rc33`.
  A farm rebuild still does not carry mini0's own saves over.
- KSP-VSE no longer exists (user: nothing to do about it).

## 2026-11-28 CURRENT: HD SunFlare v2.0, YELLOW version (user switched; not tested, the tests below used white), installed in the live game; KSP-VSE removed (user)
- `~/KSP-Retooled/GameData/HDSunflare` is the unmodified mod (zip in ~/Downloads). Never copy its files or config
  content into this repo (user: licensing). Ours is only `GameData/MiniSystem/HDSunflareCompat.cfg` (also copied live).
- VSE moved to `~/KSP-Retooled/DisabledMods/VSE` (move back to restore); also deleted from live0. Its dust disk hid the
  Sun in map view. The user identified it.
- Verified on live0 (1280x720, map view, `live0/Screenshots/novse_*.png`): white surface, corona loops, flare.
  ConfigCache has only the mod's Sun Material/Coronas. At the pad, clouds hid the disc. Live game not launched.
- Compat: TPR's Sun already had Material/Coronas, so the mod's were appended duplicates (from the cache; not
  compared in game without the patch). Flare needs no scaling: Scatterer keys it on distance in Sun radii.
- live0 screenshots/vessels: farm `stack small stretched` from VAB; kRPC python is `~/krpcLab/.venv/bin/python`.

## 2026-11-26: F=0.0237, Mun x0.42, Gilly SOI x0.88 (user) -- verified on mini0 (0 mismatches), installed, not looked at in game
- check ALL OK both datasets. Live saves/default DSNModifier -> 0.0237 (was 1). CLAUDE.md "Current design" top bullet.
- Backups: `backups/saves-before-f0237-install/`, `backups/before-f0237-install/`, `backups/tools-before-f0237/`.
- Not verified: `!TPR` block in game, a flight, westward-launch penalty (estimate), Mun gravity-assist shortcuts, Mun's
  Kerbin face (munFace.py not re-run). krpcLab farm still F=0.2. All older entries on F, Mun and Gilly are history.

## 2026-11-26 latest: GILLY_INC 90 (user) -- verified on mini0 (0 mismatches), check ALL OK, installed, not looked at in game
- Backups: `backups/tools-before-gilly90/`, `backups/before-gilly90-install/`. 12 % smaller Gilly SOI: modelled only (CLAUDE.md).
- krpcLab farm still F=0.2. Entries below saying GILLY_INC 65 are history.

## 2026-11-26 later: science space-low/high check added (check.py); no patch change
- All bodies have both (CLAUDE.md "Science bands"). Offered: scale the Sun's 1 Gm threshold to 30 Mm (x F); user to decide.
- Asked what binds below F=0.03: Gilly in Eve at ~0.0292, then Mun in Kerbin at ~0.0238. No change wanted so far. mini0 stopped.

## 2026-11-26: Mun retrograde (user) -- verified on mini0, installed, not looked at in game
- verify 0 mismatches (TPR block), check ALL OK both datasets, Kerbin face unchanged and locked (munFace.py),
  eclipses still 24 %. Details: CLAUDE.md "Mun retrograde".
- Backups: `backups/tools-before-retromun/`, `backups/before-retromun-install/` (previous live MiniSystem).
- Not verified: `!TPR` block, a flight, Minmus trip dv with a retrograde Mun. krpcLab farm still F=0.2.

## 2026-11-25 current: G = 1.5 F (0.045), MOON_MARGIN 0.95, F 0.03 -- verified on mini0, installed, not looked at in game
- User wants harder transfers. verify 0 mismatches (year 225598 s), check ALL OK both datasets. Backups:
  `backups/saves-before-k15-install-2026-11-25/`, `backups/tools-before-k15/`.
- GILLY_INC stays 65 (12 deg was offered, never chosen). mini0 boots hit NVIDIA Xid 13 hangs (2 of ~5); retry.
- Never start a second mini0 job while one is waiting: its stop.sh/boot is picked up by the first.
- Older entries on G, dv, limits are history.

## 2026-11-25 newest: SOI floor 2R+peak; Gilly circular 8.23 Mm, Minmus 450x640 km; installed, not looked at in game
- User's rule (CLAUDE.md "SOI floor"); no manual SOI override. mini0 verify 0 mismatches, check ALL OK both datasets.
- Previous tools in `backups/tools-before-soi-floor/`. Gilly binds F at ~0.0297. Gilly dv +16 %..+76 % vs stock (offered: lower GILLY_INC).
- `tools/dvAll.py` (new) replaces the older dv figures. Offered Gilly fix: GILLY_INC 65 -> 12 (not applied, user to decide).
- Older entries on Gilly/Minmus orbits and F limits are history.

## 2026-11-25 latest: F = G = 0.03, verified on mini0, INSTALLED in the live game (not yet looked at in game)
- User said implement 0.03; losing Eve's stationary orbit is accepted. Entries below that say 0.05 are history.
- `check.py` ALL OK on both datasets; `verify.py` 0 mismatches on mini0 (TPR block); mini0 stopped.
- Live `saves/default` DSNModifier 1 -> 0.03 (also FMRS saves). Backup: `backups/saves-before-f003-install-2026-11-25/`.
- That save's vessels: a rover and Jeb landed, plus asteroids whose heliocentric orbits are not rescaled.
- Still open: Scatterer TAA question below; krpcLab farm still F=0.2; `!TPR` block and flight unverified.

## 2026-11-25 15:45: KSC view "drifts right" in a new game -- cause is Scatterer's TAA, not MiniSystem
- Reproduced on live0 with the user's new save. Bisect -> Scatterer (still without it; drifts with only it + libs).
  Full mod set with only `useTemporalAntiAliasing = False` (Scatterer/config/config.cfg): no drift (SSIM 0.995 vs 0.55).
  Drift is identical without MiniSystem. Why TAA does it on Retooled 1.13.0-rc25 is not investigated (guess: jitter not reset).
- Live game NOT changed; asked the user. live0 restored (TAA on, all mods, current MiniSystem cfgs).
- Also: the new game's save has DSNModifier = 1, so it needs `tools/setDsn.py` (game closed); each new save does.
- Screenshots at KSC: kRPC can't; grab the game window with ffmpeg x11grab -window_id (id from `xprop -root _NET_CLIENT_LIST`
  on the nested Xwayland; root grab is black). 1 of 8 live0 boots crashed in d3d11 and 1 hung while loading.

## 2026-11-25: redesigned to F=0.05 (21-day year), built and verified on mini0, NOT deployed
- User: wanted more compression, accepting rearrangement as long as dv stays near stock. Chose: Minmus as a moon of Mun
  (30 deg, as close as possible), Gilly deep/eccentric/inclined, scale down until a margin gets uncomfortable, and asked
  whether re-expanding Jool's moons would bind first (it doesn't, but the user then said keep Jool at H=0.5: reverted).
- Built: `tools/config.py` (F=G=0.05, H=0.5, Mun and all moons at 0.5, Minmus 0.45 Mm/30 deg around Mun, Gilly 1.3 Mm periapsis/72 % reach/65 deg,
  Eeloo mean anomaly 4.362), `tools/layout.py` (each moon's orbit), `check.py` (rows with slack), `sweepF.py`, `phaseEeloo.py`;
  genPatch/verify use layout. Details: CLAUDE.md "Current design".
- Verified: `~/kspfarm/minisystem/mini0` (it contains TPR, so it uses the NEEDS[TPR] block):
  `BASE=data/live/bodies.json tools/verify.py data/patched/mini0.json` -> 0 mismatches; `BASE=data/live/bodies.json tools/check.py` ALL OK.
  Minmus really orbits Mun at 450000 m in the game.
- Not verified: the `!TPR` (stock) block; a flight; Minmus/Gilly visuals; saves with vessels at Minmus (reparenting breaks them).
- Traps paid: Kopernicus templates use `meanAnomalyAtEpochD` (degrees), so `%meanAnomalyAtEpoch` is silently ignored;
  genPatch now writes the D key and deletes the radian one. The new kRPC client wants `krpc.connect(port=...)`.
- INSTALLED in the live game 2026-11-25 (user said install): MiniSystem.cfg + MiniSystemComms.cfg copied, `saves/default` DSNModifier set to 0.05.
  Backup: `backups/saves-before-f005-install-2026-11-25/` (default save + old MiniSystem). Not yet launched by me: the first in-game look is open.
  Still old F=0.2: the krpcLab farm.
- (older note, now partly obsolete) the live game and krpcLab farm held the F=0.2 patch.
  Deploying changes the user's game (old saves, Minmus reparent): ask first. Then re-copy, re-run `miniSystem.sh`, and refresh the
  "MiniSystem" notes (`grep -rl MiniSystem ~/krpcLab ~/kspfarm/README.md ~/.claude/docs/ksp.md`: they say F=0.2).
- 2026-11-25 later: user asked to scale CommNet. Added `MiniSystemComms.cfg` (antennaPower tiers) and `tools/setDsn.py` (DSNModifier = F in a
  save; NOT run on the user's saves). Verified antennaPower values in mini0's ModuleManager cache; no flight test.
- 2026-11-25 eclipse/waypoint report (user screenshot, UT ~2 days): reproduced on `~/kspfarm/minisystem/live0` (reflink copy of the live
  game, MechJeb removed to kill a compat popup, kRPC 50200; drive it with `tools/farm/live.py`, shots in `logs/shots/`).
  It is a real total Mun eclipse (new moon UT 39542 over the KSC): Scatterer blackens the sky inside the umbra (176 km radius).
  Mun's distance is the same as in the F=0.2 install (H=0.5), so this is not new since the F change; stock-with-TPR umbra is 149 km.
  The GAP `KSC` waypoint (Kerbin -0.04995, -74.61439) did NOT move over 20000 s of game time in live0; cause of the user's
  'keeps moving' not found (ask what moves: HUD marker, map, or vertical). Contract Configurator logs PQSCity 'IslandAirfield' errors.
- 2026-11-25 last: user asked Mun tilted + Sun x2. Done: `MUN_INC = 20`, `SUN_FACTOR = 2.0` (config.py); verified on mini0 (0 mismatches vs live
  dump), check ALL OK on both datasets; INSTALLED in the live game (game was closed). Not yet looked at in game.
- 2026-11-25 Ike tilted 30 deg (`IKE_INC`): verified on mini0 (0 mismatches), check ALL OK, installed in the live game (closed).
- Dv (hand-computed): Minmus +5 % coplanar, +22 % worst case at 30 deg; Gilly -17 % coplanar, +9 % at 60 deg; Mun -5 %, Ike -2 %.
- Limits found: tightest at F=0.05 are Dres-Jool (slack 1.49) and Mun in Kerbin's SOI (1.55); hard fail at F~0.024, Mun in Kerbin SOI (re-swept 2026-11-25; the earlier 0.021 was wrong).

## 2026-11-06 night: live game -- fixed (TPR was overwriting the patch), verified on live0, reinstalled
- User: in game "kerbin didn't seem any closer to sun". "Use farm to confirm what's wrong, fix, iterate
  until fixed", and "make sure everything close to stock other than time".
- Cause: TPR re-adds every body with explicit values in FOR[Q_TPR], after MiniSystem's FOR pass.
  The patch now runs in LAST[MiniSystem], with separate NEEDS[TPR] and NEEDS[!TPR] blocks (CLAUDE.md, "TPR").
- Verified, 0 mismatches each:
  - `~/kspfarm/minisystem/live0`, a copy of the live game: data/patched/live0.json against data/live/bodies.json.
  - krpcLab ksp0: data/patched/krpclab_ksp0.json.
  The new cfg is copied into the live game and the farm (krpcLab 26630f3).
- Solar day: the live game keeps its pre-patch 21549.4 s (TPR's value, read as a solar day). Stock is 21600.
- Expected, not a bug: the Sun looks the same size from Kerbin (radius x0.2 at 0.2x the distance).
  The change shows in map view and in the year length.
- Not verified: Sun visuals (TPR corona, Scatterer) — no screenshot taken. No new exceptions in live0's log.
- Fixed in krpcLab notes and kspSim: Kerbin sidereal is 21349.47 s (an earlier wrong 21104.69 came from a buggy run).
- Left uncommitted in krpcLab: CLAUDE.md and testInstances/README.md (also hold someone else's edit).

## 2026-11-06 night: krpcLab farm -- runs MiniSystem, verified on ksp0-5 (krpcLab f778028, not pushed)
- User: "add to krpc lab, put a note somewhere where everyone will see that it runs a modified system".
- What changed in krpcLab:
  - `~/krpcLab/testInstances/miniSystem.sh` copies MiniSystem plus the live Kopernicus, KSPTextureLoader
    and BurstPQS into `~/kspfarm/base` and ksp0-5. `--stock` removes it again.
  - `strip.txt` keeps KSPTextureLoader, and `mkbase.sh` installs MiniSystem.
  - kspSim warns on models probed on the stock system.
- Verified: `tools/verify.py` gave 0 mismatches on all six (`data/patched/krpclab_ksp<n>.json`). kspSim tests pass.
- Notes added at the top of krpcLab CLAUDE.md, README, HANDOFF, testInstances/README and kspSim/CLAUDE.md,
  and in `~/kspfarm/README.md` and `~/.claude/docs/ksp.md`.
- Left uncommitted in krpcLab: CLAUDE.md and testInstances/README.md. Both also hold someone else's earlier
  one-line edit (NiftyNebulae -> "other projects"), as do docs/farmSetup.md and docs/testInstances.md.
- Open:
  - kspSim models (`kspSim/models/*.json`) must be re-probed on the new farm.
  - krpcLab baselines from before this are not comparable: Kopernicus now loads, and Kerbin's rotation is
    21104.69 s.
  - The MiniSystem farm copy is pinned. Re-run miniSystem.sh after changing the patch.

## 2026-11-06 evening: MiniSystem patch -- built and verified over kRPC, not installed (no git repo)
- User's goal: "planets really close, but not absurdly close", "no poking SOIs, leave some margin", similar
  transfer costs. They chose moons at 0.5x ("worst is 5% cheaper").
- Built: planets x0.2, Kerbol GM x0.2, Kerbol radius x0.2, moons x0.5, tidally locked moons re-locked,
  sunAU x0.2 (`tools/config.py` -> `tools/genPatch.py` -> `GameData/MiniSystem/MiniSystem.cfg`).
- Verified on `~/kspfarm/minisystem/mini0`: `tools/verify.py` reports 0 mismatches. That covers every
  body's SMA and SOI, the other orbital elements kept stock, the Sun's GM/radius, the locked moons'
  rotation, and Kerbin's solar day of 21600 s.
- Checked: `tools/check.py` ALL OK. Minmus 0.768 and Gilly 0.755 of their planet's SOI; Jool-Eeloo 2.36x
  clear in time; Moho 16.1 Sun radii.
- Not verified:
  - visuals: the Sun mesh at 0.2x radius, lens flare, Scatterer/EVE in the live game;
  - solar flux at Kerbin (expected 1360 W/m^2 from Kopernicus source);
  - any flight.
- Traps paid:
  - The farm base's Kopernicus doesn't load (old version, missing KSPTextureLoader), so the game silently
    stays stock. This also means **krpcLab's farm runs without Kopernicus**, unlike the live game.
  - Kerbin's rotationPeriod is a solar day; overriding it shifted the day to 21104 s sidereal.
  - The KSP wiki and Fandom block bots.
- Open items, in order:
  1. Visual check in the live game.
  2. Measure solar flux at Kerbin with a vessel in flight.
  4. `git init` and commit when the user asks.

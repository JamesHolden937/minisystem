# HANDOFF — read this first, rewrite it last

## 2026-12-19 latest: PROCEDURAL CLOUD MAPS (Eve, Kerbin, Duna, Laythe) -- generated, loads in game on kscale1, NOT judged visually yet
- User rejected tiling the stock maps; asked for systems at correct size in metres. Own generator, nothing of the mods' textures is stored: `tools/procClouds.py` (driver; `FORCE=1` regenerates, else skips existing; args = body or map names),
  `tools/cloudMaps.py` (MAPS list + `write_cfg` -> `MiniSystemClouds.cfg`, `@EVE_CLOUDS:LAST[MiniSystem]`), `tools/procWeather.py` (flow field), `tools/checkScale.py` (size ratio vs stock, 1 = same metres), `tools/checkSphere.py` (lat uniformity, seam).
  Textures go to git-ignored `GameData/MiniSystem/PluginData/Clouds/` (1.2 GB). **Generator is on the GPU (CuPy raw CUDA kernels, `tools/gpuKernels.py`; venv `.venv` with `cupy-cuda13x`, run `.venv/bin/python tools/procClouds.py`): all 37 maps in ~80 s.** `PREVIEW=dir` writes 4096x2048 previews, `tools/renderGlobe.py map.png out.png lat lon ...` renders them as a globe (white cloud over blue). Must be copied with the rest of GameData/MiniSystem to the live game (NOT done: live game still has the old Eve-tiled cfg+textures? check `PluginData/EveTiled` there and delete it).
- 2026-12-19 later (user: first version looked striped/artificial): weather maps now average 4 diffused (Lagrangian noise) back-traces, T 1.2, jets 0.45, tracer seed small scales only HF=0.4; the detail pass is cellular (Worley) bubbles with lognormal intermittency envelopes (cumulus fields beside smooth sheets), octave amplitudes fitted on the OUTPUT spectrum after the quantile map; sparse maps get a Gaussian-smoothed latent. Scale ratios 0.8-1.25 for all weather maps (checkScale); bc4 noise maps (small Weather/Snow, Eve) unchanged. Only Kerbin is installed in the live game. NOT seen in game since the rewrite.
- 2026-12-19 even later (user: Kerbin had few clouds, mostly at the poles): the latent had no real zonal climatology (equator cover 21 vs stock 45, top layer 1 vs 56; cover/type correlation +0.64 vs stock -0.15; type map reversed). Now `ZonalRef` (procClouds) quantile-maps every wx_* and bc4 map PER LATITUDE BAND (48 bands, blended) onto the stock's distribution in that band; type recipe decoupled from coverage. `tools/checkZonal.py Body` prints zonal means + correlation (now equal to stock within 1-2). Kerbin set reinstalled live. SPVE Kerbin layers (hurricane1/3(+rain), tornado, supercell(+flank), hailstorm, Cirrus uses KerbinBase*) keep stock SPVE maps = 2.5x too big physically, not touched.
- Method: noise-like maps (Eve, small weather/snow maps) = 3D value noise on the sphere with the stock band spectrum at 2.5x wavenumbers + quantile map to the stock value distribution. Weather maps (Kerbin/Laythe base+top, Duna storm/cirrus, Laythe rain/fog, scaled 2D maps) = a moisture tracer
  advected BACKWARDS through a flow (zonal jets, waves, vortices) on a 4096x2048 grid, diagnostics (vorticity, front strength, jet shear, speed) per layer recipe in `procClouds.weather_field`, plus per-octave fine detail solved so each band carries the stock share of variance. Fields are isotropic in metres (checkSphere: east/north ratio 0.86-1.04 all latitudes, no seam).
- Scale check (checkScale): Eve 0.89-1.06; Kerbin base cov 0.80, type 0.96; Laythe base 0.79/0.78, Rain3 0.84, Rain3Type 0.98, fog 0.83. OUTLIERS to fix: DunaStormCoverage 8.6 (stock = few huge storms), LaythePyroCoverage nan / PyroType 11.6, DunaCirrus 1.8, KerbinTopType 1.57, small Weather/Snow maps 1.4-1.8 (sparse, metric unreliable), 2D scaled maps unreliable (checker reads one channel).
- In game (kscale1, Quarter): MM applied the cfg (69 refs in the cache), maps load, no texture errors. Kerbin from 150 km: patchy cloud, blocky look (probably EVE's reduced-res march at 1600x900; not compared to stock). At 6 km the sample point was clear sky: ground-level look NOT judged.
- NOT done: Jool bands (needs band-aware generator: alternating jets + vortices, profile from `TPR/PluginData/Jool_Clouds`), localised storms (Kerbin hurricanes/tornado/supercell, Laythe_Rain_Type map not found), flow-map export, snapshot crossfade for time change, live in-game generator (idea: pure function of position+UT, GPU/Burst, needs an EVE hook), normals/bump maps (bump turned off on layers whose colour map changed: `BUMP_OFF`).
- kscale1 testing: `kspfarm start kscale1 --no-wait` (reports starting forever, game is up), `kspfarm do kscale1 load default/k_orb_Kerbin6 scene=flight` (mkOrbitSaves ALT), camera via kRPC 0.9 client in a venv (`pip install krpc`), port 50220. live0 is OLD (TPR Stock): don't use.

## 2026-12-19 newest: SYSTEM x2.5 (user), INSTALLED in the live game, Not looked at in game by the user yet
- **How**: TPR `Scale = Quarter` (set in the game's `GameData/TPR/Settings.cfg`, was Stock): radius, GM, every SMA, Kerbol x2.5, SOIs conformal, atmosphere depth NOT scaled. `config.SIZE = 2.5`; F, G, H unchanged (relative to the Quarter
  dump `data/live/bodies_quarter.json`, which `genPatch.py` now uses for the only block; the `!TPR` block is gone). `MINMUS_PERI` and vacuum `layout.PEAKS` x SIZE. `check.py` ALL OK (`BASE=data/live/bodies_quarter.json`), verified on a farm instance, 0 mismatches.
- **Terrain** (`tools/terrainScale.py` -> `MiniSystemTerrain.cfg` + `MiniSystemOrbit.cfg`): vacuum bodies similarity x2.5 (deformity/offset/crater/height windows). Eve/Duna/Laythe/Kerbin: noise frequencies x2.5 + a small-scale `_MiniDetail` layer (`DETAIL`
  dict; Kerbin also amplitudes x0.85). Orbit meshes: every PQS body gets `%cacheFile = TPR/Cache/<Body>_mini.bin` + `exportMesh` so Kopernicus rebuilds them from the PQS (verified: 15 files written on first boot; delete them after a terrain change).
- **Measuring**: `kRPC surface_height` is only right when the active vessel is at that body (maps load on demand; Duna was scanned as flat 434 m, really 5860 m). `tools/mkOrbitSaves.py` + `tools/farm/scanAll.py PORT STEP OUT [Body..]` do it (INST env = instance).
  Real stock baselines (`relief_stock_real`): Duna max 5860, slope300 .150, slope3k .091; Eve 3445/.060/.033; Laythe 3462/.080/.041; Mun 8073. Result at 2.5x: Duna 6137/.158/.068, Laythe 3626/.061/.026 (still low), Eve 3450/.056/.028, Kerbin peak 12.4 km, slopes ~stock,
  highlands a bit large. More amplitude on Duna overshoots slope300 and barely moves slope3k; Laythe barely reacts (its detail layer only acts on land).
- **Firefly**: `MiniSystemFirefly.cfg` scales `strength_base` and each body's `particle_threshold` by sqrt(2.5). Semantics not decompiled; not seen in game.
- **Install state**: `GameData/MiniSystem` (copy of repo folder), `DisabledMods/{KerbinScale2Test,MiniSystem.f002.old,BoulderCo}`; backup of saves + old Settings: `backups/pre-2p5-20261219/`. Existing saves with vessels in flight will be wrong (SMA x2.5); KSC start is fine.
- **NEXT PRIORITIES (user, 2026-12-19), in order**:
  1. **Clouds**: Eve DONE (see entry above), now every other atmosphere planet. StockVolumetricClouds `Clouds/clouds.cfg` (Eve-clouds1 ~l.1648, Eve-clouds2 ~l.1766) and SPVE `Planets/Eve.cfg` (Eve-global-storm etc.): global coverage/type maps wrap the 2.5x sphere so structures come out super wide; no tiling key
     found (only absolute-metre `baseNoiseTiling`, painterTiles `size`, SDF maps). Needs orbit screenshots (orbit saves: `tools/mkOrbitSaves.py`, `kspfarm do NAME screenshot`; the probe dialog "crashed into Kerbin" is harmless).
  2. **Scatterer**: review atmosphere configs (`StockScattererConfigs/Planets/*/atmo.cfg`); TPR Quarter already scales load/unload distances for Eve, Kerbin, Duna, Jool, Laythe; atmosphere depths are stock-sized.
  3. **DSN / CommNet**: re-check at 2.5x (`MiniSystemComms.cfg` generated from F/H; DSN levels via `tools/setDsn.py SAVE_DIR`, DSNModifier = F, game closed; never measured in flight).
- **Also open**: Laythe/Duna slope3k tuning, Kerbin Mun-shadow EVE entry lost with BoulderCo, dvAll/eclipses/docs not regenerated for 2.5x, krpcLab farm still F=0.2.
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

# HANDOFF — read this first, rewrite it last

Design, commands and traps: `CLAUDE.md`. How each visual layer works: `notes/visuals.md`. The long history up to 2026-12-20 (every earlier F, tilt and
moon design, with its measurements): `git show cb448ec:HANDOFF.md`.

## 2026-12-22: procedural Mun, fourth iteration (offline only; user has not judged it yet)
- User wants own heightmaps (TPR's large features look too big at x2.5): all round bodies, keeping about the current maximum heights; irregular ones later.
  Mun first. No in-game test until the user asks. After iteration 1: "lack the massive dark seas", "much more variety"; need not match TPR, may beat it.
- `tools/procMun.py [--seed N] [--out F]` -> `logs/procMun/mun.npz` (4096x2048, ~17 s); `tools/renderBody.py Mun F` -> `globes.png`, `close.png` beside
  the current Mun. Heights about 4030-20630 m above the radius, median 11000, like the current x2.5 Mun.
- Iteration 4: user said to drop the near side / far side split and get coherence another way, "make different features aware of each other".
  Now one history (`build()`): basins and old craters interleaved (impacts erase nearby relief, throw bright streaks), lava in the lowest basins (so
  seas gather where they overlap), ridges/graben ring the seas, rilles/domes/fractured craters on shores, one ringed basin last, crater chains and
  jumbled antipode tied to basins. Not yet judged. Earlier feedback: near/far side is as close a likeness to the Moon as wanted, no copied layout.
- Colour (user: "a little plain", use Parallax's orbit PBR): the Mun's orbit mode is `FromTerrain` (ground textures and per-body reflectance already
  apply from orbit), so per-place variety can only come from the colour map (+ height, bump). Added brown/blue hues by history: sea lavas, deep rock
  in basins, blue-white fresh ejecta, dark ash on shores. Never seen in game.
- Rays (user: "fix the ray systems", should they change the height map?): now many thin straight broken streaks, albedo only; their relief is chains of
  secondary craters placed along the strongest rays.
- Rings and highlands (user: rings too concentric and even, highlands too uniform): rings are lopsided wandering arcs; highland tone varies by
  basin ejecta provinces, buried lava patches, elevation and each larger crater's own rock.
- Seas (user: "don't look great", then "fix them"): flood() now spreads lava by connectivity from the basin over the terrain (no circular mask),
  shallow lava is see-through, rims ghost through, lobed flows of differing tone on top; basin rings stronger. Lone basins still read round from orbit.
- Not looked at closely: rilles, ridges, domes, the poles, the view from low altitude since iteration 3.
- Not done: biome map, export to the game's formats and cfg (8192 wide for the heightmap), `_VC1` crater and noise mods (would sit on top),
  easter-egg and launch-site positions.
- Per-save variety (user asked): not possible with Kopernicus alone (maps load at game start). Options: pick one of several pre-made seeds per
  install; per save would need a plugin swapping maps and rebuilding the PQS and orbit maps on load (not tried).
- Plan for Kerbin later: stream power erosion on a cubed sphere, not on the lon/lat image. `data/live/peaks.json` has Duna at 461 m (terrain notes: ~6 km).

## 2026-12-22: Duna dust storms -- repainted, installed in the live game (user has not looked yet)
- User: "sure. write the procedural generator and get the maps. be sure to test in game" (replacing the tiny spots with Mars-like storms).
- `tools/dustStorms.py` writes `DunaDustScattered.dds` + SDF; details in `notes/visuals.md`. Old maps: `backups/duna-dust-pre-mars/`.
- Seen on kscale1 from 600 km (18 views), 150 km and 40 km: fronts and plumes show, headings as designed. Not looked at: from the ground, map view.
- kscale1 and GPU memory: it needs 13.3 GB + 1 GB reserve. A temporary config (copy of `~/.config/kspfarm/config.json`, `reserve_vram_gb` 0, passed as
  `KSPFARM_CONFIG`) gets it in. `kspfarm start` blocks until a save is loaded: load one with `kspfarm do` once the menu is up, or the start fails after 1 h.

## 2026-12-22: Duna "tiny spots" and SPVE aurora -- answered, nothing changed
- User asked if Duna's spotty clouds are intended, and to check the SPVE aurora. Judged from the maps only (no instance fit in GPU memory).
- Duna: the spots are stock's `DustScattered` layer, kept at stock km size and coverage (6.25x as many), so they look 2.5x smaller on the planet. Offered:
  put that one map back to stock's. Seen in our map: a few curved cut edges (`cloudBomb` patch seams).
- Aurora: untouched by MiniSystem; altitudes are metres and atmosphere depth is unchanged. The oval and its streaks come from global maps, so they are
  2.5x wider in km than stock-size. Left alone unless it looks wrong in game.
- farmSync fails to rebuild trainer0/viz0 (another project's recipe: `GameData/ContractPacks/GAP` missing).

## 2026-12-22: tall clouds -- fixed and installed in the live game (user has not looked in game yet)
- User: clouds look more "vertical" than stock; then "fix it so storm towers look like stock".
- `KerbinTopType.dds` and `KerbinBaseType.dds` regenerated (`procClouds.py`: `TOP_KM`, `TOP_W`, `TYPE_KM`); no other map or cfg changed. New check:
  `tools/checkTowers.py`. Storm towers per million km2 398 -> 37 (stock 41), median width 1.4 -> 8.5 km (stock 10.7).
- Seen on kscale1 from 16 km at five daylit equatorial spots, old / new / stock: `logs/shots/stormTowers.png` (not in git). Not looked at: from the
  ground, high latitudes.
- To undo: the two old maps are in `backups/clouds-pre-towers-20261222/`.
- Seen in passing: at the equator, lon 61, a straight-edged dark patch on Kerbin's ground, with old and new maps, not on every boot. Not looked into.
- Stock-scale run on kscale1: replace the MiniSystem link by a folder holding a dummy non-cfg file, or `kspfarm` finds no measured profile and refuses
  (guesses 14.8 GB of GPU memory). kRPC on kscale1 answers only after a save is loaded.

## 2026-12-22: horizon clouds, other planets -- Laythe added, installed in the live game (user has not looked yet)
- User: "Does this work on other planets as well? Make sure it does". The plugin works on any body with a node; Laythe was the only other one with peach
  horizon clouds and got one. Eve, Duna and Jool match a stock-size game without it and are left out: reasons and numbers in `notes/visuals.md`.
- Tuned and checked with the TUNE build (horizon, near clouds, Sun at 25 and 10 deg, 150 km, Kerbin noon). The release build was only seen to load both
  nodes ("CloudHaze installed for Kerbin, Laythe", on mini0 with Scatterer lent to it): kscale1 no longer starts, its measured GPU memory rose to
  13.3 GB and about 13.1 is free with the desktop running. Close other GPU programs before the next kscale1 run.

## 2026-12-22: horizon clouds -- white at noon on Kerbin, installed in the live game (user has not looked yet)
- User: "the clouds look reddish at the horizon at noon on kerbin. fix that, without changing the look of anything else".
- New plugin `MiniSystemCloudHaze.dll` (`tools/cloudHaze/`) + `MiniSystemCloudHaze.cfg`. Cause, method and numbers: `notes/visuals.md`, "Horizon clouds".
- Checked on kscale1 with the game paused (off / on / off): only the horizon clouds change; ground, near clouds, Sun at 15 deg and the 150 km view at
  noise level. At a Sun of 32 deg the change is partial, by design. Loads without errors on mini0, which has no Scatterer.
- Not checked: map view, water reflections of far clouds, a whole flight. To turn it off: delete the cfg from the live game.
- If the user wants it warmer or whiter: `strength` in the cfg (0.45 leaves a slight cream, 0.6 is neutral).

## 2026-12-22: docs -- rewritten for the x2.5 system
- README, CLAUDE.md and this file rewritten; `notes/visuals.md` is new. The delta-v page (`docs/`) had pre-x2.5 data: `exportSim.py` now reads the x2.5 base,
  and legs, assists, moons and comparison are recomputed. Routed from Kerbin (direct + assists, m/s; unpatched in brackets): Mun 1720 (1134),
  Dres 5345 (2654), Eeloo 6034 (2310), Duna 9846 (1656), Moho 10560 (3076), Jool 10909 (4793), Eve 11152 (2550). No pair is cheaper than unpatched.
- `verify.py` on mini0: 0 mismatches against the x2.5 design (`data/patched/mini0.json`); `check.py` ALL OK.
- GitHub Pages shows the new data only after a push (not pushed).
- kscale1's recipe now links MiniSystem and adds `test/saves`: today's automatic rebuild had dropped both. The recipe's steps were dry-run, not used for
  a rebuild yet. Its extra saves (`c_orb*`, `g*`, `lc*`, and `c0_*`, `g0*`, `lc0_*` at stock size) and raw Parallax bakes were restored by hand, and exist only there.

## 2026-12-20: clouds, atmosphere, re-entry effects -- installed (user has not looked at Duna, Eve or Jool)
- Cloud maps for Kerbin, Laythe, Duna, Eve and Jool checked in game against stock at the same scale; pictures in `logs/shots/{cloud,laythe}Compare.png`.
- Not seen in game: Duna's storm close up, clouds in map view, the re-entry effect thresholds, and Scatterer on the other four bodies and at dusk.
- Known leftovers: gaps inside Kerbin's cumulus fields are clearer than stock's thin grey cover; Eve from above may be slightly whiter than stock; Duna's
  storm vortices don't sit exactly on the storm.

## 2026-12-19: x2.5 system, terrain, orbit maps -- installed (not confirmed by the user in game)
- Save and settings from before: `backups/pre-2p5-20261219/`. Vessels in flight from older saves have wrong orbits.
- Only Duna's and Minmus's Parallax maps were looked at in game.

## Open, in order
1. User's look at the tall clouds, the horizon clouds and the other planets' clouds.
2. **CommNet: the live `saves/default` has `DSNModifier = 1`; the design wants 0.02**, so ground stations reach 50x too far there. Game closed:
   `python3 tools/setDsn.py ~/KSP-Retooled/saves/default`. Never measured in flight.
3. krpcLab's farm runs the current x2.5 patch (same `MiniSystem.cfg`), but its notes still describe x0.2: `~/krpcLab/{README,CLAUDE}.md`,
   `~/krpcLab/{testInstances/README,kspSim/CLAUDE}.md`, `~/kspfarm/README.md`, `~/.claude/docs/ksp.md`. Its pinned copy lacks the new plugin (no effect: no
   Scatterer there).
4. Terrain: Laythe's and Duna's 3 km slopes are still below stock.
5. `dvAll.py`, `tiltPlanes.py`, `scaleTry.py` still read the pre-x2.5 dump.

# HANDOFF — read this first, rewrite it last

Design, commands and traps: `CLAUDE.md`. How each visual layer works: `notes/visuals.md`. The long history up to 2026-12-20 (every earlier F, tilt and
moon design, with its measurements): `git show cb448ec:HANDOFF.md`.

## 2026-12-23: what each body should be -- under discussion, nothing built
- Ideas, numbers and stock reference pictures (all 16 bodies): `notes/procPlanets.md`, "Body identities". Tylo's squashed shape
  has its numbers and passed a plain test in KSP; it is not in the mod yet. The whole design, with open decisions, is in the doc linked under "Body identities" in `notes/procPlanets.md`.

## 2026-12-23: erosion-like PQS noise for Kerbin -- offline prototype, user has not judged it
- User: wants a better noise layer than the PQS's for the planned height maps, cheap, erosion-like, per biome; "use a simple standalone renderer, not Ksp".
- `tools/erosion/`; method, costs, limits: `notes/procPlanets.md`, last section. Pictures: `logs/erosion/biomes_{view,top}.png`, `compare_*.png`.
- Next, if the user likes the look: Kerbin's eroded height map (the noise needs its valleys), then a Burst PQSMod.

## 2026-12-23: procedural Mun -- third version built offline, user has not judged it
- User's brief: "make it feel like the mun, but also feel real and believable. that should be our philosiphy. keep the vibe, but make it believable"; the start-of-session version was "mostly fine".
  Rule for every body: what do players remember and love about the stock one? Keep that, redo everything else. Realism explains the stock oddities, it does not correct them (JNSQ's mistake).
- `tools/procMun.py` = that version refined: grey, fjord-like shores (user's idea: valleys drowned by lava), great dark craters with canyon tails, rockfall. Method, numbers, places, lessons: **`notes/procPlanets.md`**, "Mun prototype".
  Pictures (not in git): `logs/procMun/stockBlotchyFjords.png`, `closes.png`, `shine.png`. Maps: `logs/procMun/mun.npz` (now), `blotchy.npz` (before the fjords), `start.npz` (start of session); older code: `git show 78f0835:` / `72210ab:tools/procMun.py`.
- **"Plastic" from orbit is mostly Parallax's gloss setting**, and a roughness map is impossible in its orbit shader; the fix is a small config change, proposed and not applied (same notes section).
- **Next: custom PQS** (user: "if you think it's good we can move onto custom PQS"; Claude judged it good). Plan with facts: notes, "Custom PQS for the Mun"; first step is offline.
- No game test until the user asks. Unchecked: which longitude faces Kerbin; arches and memorial on TPR's Mun; 16k maps plus live crater stamping undecided (767 m pixels are blurry from the cockpit).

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

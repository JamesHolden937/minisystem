# HANDOFF — read this first, rewrite it last

Design, commands and traps: `CLAUDE.md`. Visual layers: `notes/visuals.md`. Our own planets: `notes/procPlanets.md`. The long history up to 2026-12-20 (every
earlier F, tilt and moon design, with its measurements): `git show cb448ec:HANDOFF.md`.

**Next step: Kerbin's climate features within biomes** (offered 2026-12-25, no answer yet). Also offered, no answer: smaller craters (5-40 m) on the Mun; they need the finer mesh, which is in.

## 2026-12-25 evening: Kerbin -- a whole new planet, finished offline (d3a063c); in the game only its milder air
Everything with numbers, rules, all of the user's words and limits: **`notes/kerbin.md`**. Here: what came out, how the user decides, what is open.

**What the user wants**
- Two lines for Kerbin: "kerbin is kind of like a nursery in the game", and "earth, but more green, perfect, and no big cities". Not flat, not tamed: "an absolutely stunning gorgeous home ... make it recognizably stock kerbin".
- "we probably shouldn't be hand placing anything, except for the stock height map and biome map as reference. Everything else should be logically generated." "make sure all rules use our land." Everything runs by rule now.
- "we've got to preserve shape though. it's got to be kerbin."
- Looks at pictures and says what feels wrong. Twice that found a missing cause in the rules, not a matter of taste: cliffs at the space center ("wouldn't strip islands feel better?": river sand was missing), rivers "very straight and geometric" (they
  followed the pixel grid). So look for the missing cause before placing anything by hand.
- Laythe waits: "Let's work on kerbin first". Kerbin must not be toned down for Laythe; Laythe gets really alien instead (`notes/worlds.md`).

**What exists**
- `data/kerbin/biomes.npz` (+ `.png`): **final, frozen**, chosen from three maps ("number 2 is good enough ... save that as the final version, along with the heightmap"). Coasts, mountains, highlands and ice as stock; deserts, badlands, tundra moved to
  where the climate wants them, at stock's shares.
- `data/kerbin/height16k.r16`: 16384 x 8192, 576 m a pixel, 268 MB, **not in git** (format in the notes; `height4k.png` is). `tools/kerbin/make.sh` makes everything again in 7 min: climate and rivers in turn, waves, coast rules, planet, checks.
- `region.py` cuts squares out of the planet, `view.py` draws them. Pictures: `logs/procKerbin/{globes,planet,map,arrival,sheet,shoreMaps,riverMaps}.png`.
- **In the live game:** only `MiniSystemAir.cfg` (user: "sure, we could mild out the middle latitudes"): milder between 30 deg and the poles, air up to 7.6 % thinner near 55 deg. Undo: delete it. krpcLab's pinned copy does not have it.

**Checked** (all on the saved files, 2026-12-25): `checkWhole.py` 11 of 11, `check.py` exit 0. 98.6 % of the globe agrees with stock on land or sea; finished ground against the land the rules used 0.99; 96 % of the land above 3 km is mountain biome;
rivers unbroken, none touches itself; space center level at 64 m, nearest water 5.6 km. Rain, waves and river sediment were set or tested on the real Earth (rain: typically off by a factor 3 at one place, pattern right; waves 0.4 m; sediment a factor 3 to 4;
the real values are from memory). Air: `airTemp.py check` on mini0, within 0.1 K.
**Not checked:** none of the new ground has been in KSP; nobody has flown in the milder air; the user has not commented on the finished planet or the final pictures yet.

**Open, in order**
1. User's verdict on the finished planet.
2. "we should mostly use the climate to place features within biomes": done for woods, dry grass, tree line and snow. Not done: which of Parallax's own trees stands where (user: no new trees, "too much might start feeling
   too earthy"), wetlands, oases, shores by warmth.
   Badlands look like sand with pits, not striped red canyons (`fineNoise.py`: the fine terrain with and without, biome by biome; it needs mesh level 12).
3. Mountains: only one kind in the ground. `planet.npz` already holds an origin (folds, blocks, volcanoes ...) and a ridge direction for each range. When asked to start on them (in the same message as the blunt river ends, 6.): "let's worry about that later".
4. Into the game: maps for Kopernicus; Water and Shores of the biome map fitted to our coast; a terrain plugin like the Mun's (`ground.cpp` is what it must do: cliffs and all detail under 576 m); textures and plants; **TPR's `MapDecalTangent` "KSC" must go**,
   it stamps the flat 15 km square on which the space center stands today.
5. Distant woods as a raised canopy (user's idea): works in the viewer only. Dense forests in Parallax were measured on kscale1: 3 to 5.5 ms a frame if trees turn flat at 800 m; the user likes them.
6. Small: rivers end bluntly where their water begins (a painted stream bed could hide it); hills of 170 to 260 m 5 to 15 km from the space center, where rivers are turned aside; a few rivers end in small lakes; the one tiny joke
   stretch of fjords on the equator and the biome "Cornfield" (`notes/worlds.md`) are not built.

**Traps paid**
- **Look at the finished result, not at a stage before it.** Cliffs had lifted the space center to 120 m behind a rim, and only the fine ground showed it; rain had flattened the jungle belt, fjords had cut into the ice cap, and only the whole globe showed it.
- A rule must read the same land that is built. Rules on stock's heights agreed with our ground at 0.29.
- Water is what lies below sea level in stock's height map; its biome map paints the shallows as Shores (4.5 % of the globe).
- Tune simulations on Earth, never on Kerbin: a wind that turned the wrong way round showed at once there (the tuner pushed it to zero).
- Several `view.py` at once overwrote each other's scratch files (garbled picture, failed run); they carry the process id now. `whole.py` still must run alone.
- `moveBiomes.py freeze` refuses while the final map exists. Don't delete that map: every later step is built on it.
- `logs/` is not in git: `logs/procKerbin/whole/` (7 GB) and `logs/stockMaps/Kerbin/` (stock's maps, from `stockMaps.py` and `stockBiomes.py`) are needed to build and view.

## 2026-12-24: the Mun's mesh at level 12 -- installed in the live game, rocks not seen yet
- User, after the measurement below: "just install it." `LEVEL` in `tools/munpqs/export.py` writes it into `MiniSystemMun.cfg`: `Preset` nodes for Kopernicus and `spawnChance / 64` for the rocks.
- **Checked on mini0** (no Parallax there): Kopernicus edits all three presets; the game runs level 12; the user's ship landed at 30, 80 on a copy of the live save was set on the new ground by the game
  itself (it compares the save's `PQSMax`), 18 of 18 parts, about 1 m higher, turned 6 deg, still.
- **Not checked:** the rock patch from the config (kscale1 did not fit: 0.2 GB of GPU memory short). The same factor was measured at run time through `MeshLevel.cs`. Look at a landing spot on kscale1 when it fits:
  boulders everywhere = the patch did not apply.
- Undo: `LEVEL = 9`, `export.py --cfg`, copy the cfg. Save from before: `backups/default-before-munLevel12/`.

## 2026-12-24: the ground is flat from close up -- cause found, cost measured
- User: "the current mun is good, but from the ground it can be flat and boring". The skyline is not the reason: from ground under 5 deg its highest point is 5.3 deg up (median), the real Moon's 4.3.
- **The game drew the Mun at mesh level 9 (points ~100 m apart), not 12**: `settings.cfg`'s terrain preset overrides the config, so the craters under some 300 m were not there.
- Level 12 costs 0.3 to 0.8 ms a frame at 3200x1800 (6-7 ms in all; 60 Hz allows 16.7), level 13 up to 1.1. Only if the rocks are thinned to match; otherwise they multiply by 4 per level.
- Numbers, traps, what is not checked: `notes/mun.md`, "Mesh level". Tool: `tools/farm/meshLevel.py`. kscale1 is back to 1600x900 without the test plugin.
- Other ideas given to the user: rocks round fresh craters and at the foot of slopes, landmarks worth landing at.

## 2026-12-24: flowchart of how the Mun is generated
- User asked for it: every step's inputs, settings and measured outputs. `logs/procMun/munPipeline.html` (not in git), also published as a private artifact, "How the Mun is made".
- A snapshot of the fourth version: it does not follow later changes to `procMun.py` or `craterLayer.h`.

## 2026-12-24: our own Mun, fourth version -- installed in the live game, tested on kscale1
- User: "I think we should probably have a rule that relief should be a bit higher than realistic ... if agree, re-generate the mun based on that principle." Agreed; rule and reasons are in
  `procPlanets.md`, numbers in `notes/mun.md` ("Sizes and battering"). Same places as the third version; mountains and basin walls taller, highest point 16.0 km (was 14.1), slopes unchanged.
- Pictures: `logs/munTour/{g4,n7}/` (`sheet.png`: third version left, fourth right).
- Undo to the third version: `backups/mun-before-relief/`. Saves: `backups/saves-before-relief/`. No craft was at the Mun.
- `munTour.py low` can crash with "not enough values to unpack": the game had not written its log yet; run it again. Don't run two `demo.py` commands at once: both compile the same file.

## 2026-12-24: our own Mun, third version -- replaced by the fourth
- User picked strength 2 of three: "get #2 into my game". Smaller features, separate seas, ray craters, dark-floored craters, more battered; highest point 14.1 km (was 20.4).
- How, sizes against the real Moon, places: `notes/mun.md` ("Sizes and battering", "The map"). Pictures: `logs/procMun/battered/`, `logs/munTour/{g3,n6}/`.
- Also changed: rocks up to 20 km height (`MiniSystemMun.cfg`), twice to four times as many wide craters in the fine ground on lava, sea and biome names moved to the new places.
- Undo to the second version: `backups/mun-before-battered/` (cfg, plugin, `Mun` folder). Saves: `backups/saves-before-battered/`. No craft was at the Mun.
- **Not checked:** the same list as below. Rocks and frame rate were seen at one landing spot only (sea, -17, -25).

## 2026-12-24 11:50: our own Mun, second version -- replaced by the third
- User, after the first version: "The rugged highlands are too perlin noise like. also I swear vram usage went up, but maybe it's just me. also there's some flickering on the night side sometimes."
- **Highlands** rebuilt without noise: worn craters on craters, ejecta swells, mountain rings as cliffs. Some great craters and canyons moved (6, 60 lost its canyon).
- **Night flicker** fixed: sunlight went through the Mun on far slopes; a small shader now shadows them. Flickering pixels down to the stars' own.
- **GPU memory:** our Mun uses 0.1 to 0.45 GB less than TPR's at the same spots. The game was updated the same day; that was not measured.
- Also fixed: a straight cliff up to 400 m high along longitudes -63 and 146.
- How, numbers, places: `notes/mun.md` ("The map", "In the game"). Pictures: `logs/munTour/{g2,n2,n5}/`.
- Undo to the first version: `backups/mun-before-highlands/` (cfg, plugin, `Mun` folder). Undo to TPR's: delete `MiniSystemMun.cfg` from the live game. Saves: `backups/saves-before-highlands/`. The live
  save had one craft in orbit at the Mun (35 km), none landed: terrain changes would bury or drop a landed one.
- **Not checked:** arches, monoliths and memorial; the change from orbit view to ground while descending; a real landing; the night shadow in IVA and on the map screen.
- **Found, not fixed: the other bodies' relief shows twice from orbit** (`notes/visuals.md`, "Relief shows twice"). Proposed to the user, no answer yet.
- krpcLab's pinned copy still has TPR's Mun.
- Traps: a new mod folder in a farm instance makes the farm treat it as unmeasured and refuse to start (GPU margin): put helper DLLs in the instance's `GameData/FarmAgent/` (`FrameLog.cs` for `munTour.py
  low`) and delete them after. `kspfarm restart` has no `--no-wait`: `stop`, then `start --no-wait`, poll `kspfarm do kscale1 status` (menu after 25 to 70 s). Unity needs its own `compatlibs` on
  `LD_LIBRARY_PATH` (`night/build.sh` does it).

## 2026-12-23: the Mun's gloss removed -- installed in the live game, not seen in game
- User: "should the dark areas be more glossy? vice versa? neither? do what is realistic". Answer: neither; moon dust is matt everywhere. Applied to today's Mun,
  from orbit and on the ground. Facts, and what Deferred changes: `notes/visuals.md`, "Gloss".
- Undo: empty `MATT` in `tools/bake/convert.py`, and remove the Mun's `@ShaderProperties` block from `MiniSystemParallax.cfg` (repo and live).
- Not tested: the look. Offered, no answer yet: Moho, Gilly, Ike, Dres, Tylo and Bop matt too (not Minmus and Vall: ice can shine).

## 2026-12-23: what each world should be -- under discussion, nothing built
- Ideas, decisions and the link to the user's design doc: `notes/worlds.md`. Tylo's squashed shape has its numbers and passed a plain test in KSP; it is not
  in the mod.
- Waiting for the user: whether Vall takes Eeloo's cracks, and a giant volcano on Duna above the height limit.

## 2026-12-22: clouds -- all installed in the live game, user has not looked at any of it yet
Method and numbers for each: `notes/visuals.md`.
- **Duna's dust storms:** the tiny spots replaced by Mars-like storms, as the user asked. Seen on kscale1 from 600, 150 and 40 km. Undo: `backups/duna-dust-pre-mars/`.
- **Tall clouds on Kerbin:** storm towers now as wide and as rare as stock's (`logs/shots/stormTowers.png`). Undo: `backups/clouds-pre-towers-20261222/`.
- **Horizon clouds** white at noon on Kerbin and Laythe (`MiniSystemCloudHaze`). Undo: delete the cfg from the live game. Warmer or whiter: `strength` in the
  cfg (0.45 leaves a slight cream, 0.6 is neutral).
- **All cloud maps** (12-20): Kerbin, Laythe, Duna, Eve, Jool compared with stock at the same scale (`logs/shots/{cloud,laythe}Compare.png`).
- **SPVE aurora:** untouched by MiniSystem, 2.5x wider in km than at stock size. Left alone unless it looks wrong in game.
- **Not looked at in game:** any of it from the ground beyond the above, map view, high latitudes, water reflections of far clouds, a whole flight, Duna's storm close
  up, re-entry effect thresholds, Scatterer on the other four bodies and at dusk.
- **Known leftovers:** gaps inside Kerbin's cumulus fields are clearer than stock's thin grey cover; Eve from above may be slightly whiter than stock. At the
  equator, lon 61, a straight-edged dark patch on Kerbin's ground, not on every boot, with old and new maps: not looked into.

## 2026-12-19/22: x2.5 system, terrain, orbit maps, delta-v page -- installed (not confirmed by the user in game)
- `verify.py` on mini0: 0 mismatches; `check.py` ALL OK. Live install and repo are identical (checked 2026-12-25).
- Delta-v page recomputed for x2.5 and pushed. Routed from Kerbin (direct + assists, m/s; unpatched in brackets): Mun 1720 (1134), Dres 5345 (2654), Eeloo 6034
  (2310), Duna 9846 (1656), Moho 10560 (3076), Jool 10909 (4793), Eve 11152 (2550). No pair is cheaper than unpatched.
- Save and settings from before: `backups/pre-2p5-20261219/`. Vessels in flight from older saves have wrong orbits.
- Only Duna's and Minmus's Parallax maps were looked at in game.

## Traps paid (farm)
- **kscale1 needs 13.3 GB of GPU memory + 1 GB reserve**, about what is free with the desktop running. Close other GPU programs, or pass a copy of
  `~/.config/kspfarm/config.json` with `reserve_vram_gb` 0 as `KSPFARM_CONFIG`.
- `kspfarm start` blocks until a save is loaded: load one with `kspfarm do` once the menu is up, or the start fails after 1 h. kRPC answers only then.
- Stock-scale run on kscale1: replace the MiniSystem link by a folder holding a dummy non-cfg file, or `kspfarm` finds no measured profile and refuses.
- kscale1's recipe links MiniSystem and adds `test/saves` (dry-run only, no rebuild yet). Its extra saves (`c_orb*`, `g*`, `lc*`, and `c0_*`, `g0*`, `lc0_*` at
  stock size) and raw Parallax bakes exist only in the instance.
- farmSync fails to rebuild trainer0/viz0 (another project's recipe: `GameData/ContractPacks/GAP` missing).

## Open, in order
0. Kerbin: its own list, above.
1. User's verdict on the new Mun in game.
2. User's look at the clouds in game.
3. **CommNet: the live `saves/default` still has `DSNModifier = 1` (checked 2026-12-25; the user was given the command); the design wants 0.02**, so ground stations reach 50x too far there. Game
   closed: `python3 tools/setDsn.py ~/KSP-Retooled/saves/default`. Never measured in flight.
4. krpcLab's farm runs the current x2.5 patch, but its notes still describe x0.2: `~/krpcLab/{README,CLAUDE}.md`,
   `~/krpcLab/{testInstances/README,kspSim/CLAUDE}.md`, `~/kspfarm/README.md`, `~/.claude/docs/ksp.md`. Its pinned copy lacks the plugin (no effect: no
   Scatterer there).
5. Laythe's and Duna's 3 km slopes are still below stock.

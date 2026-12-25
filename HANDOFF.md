# HANDOFF — read this first, rewrite it last

Design, commands and traps: `CLAUDE.md`. Visual layers: `notes/visuals.md`. Our own planets: `notes/procPlanets.md`. The long history up to 2026-12-20 (every
earlier F, tilt and moon design, with its measurements): `git show cb448ec:HANDOFF.md`.

**Next step: smaller craters (5-40 m) on the Mun**, offered to the user, no answer yet. They need the finer mesh, which is in. Rules for every body: `notes/procPlanets.md`, "Size of features".

## 2026-12-25: Kerbin, nothing placed by hand any more -- offline, waiting for the user's verdict
- User: "we probably shouldn't be hand placing anything, except for the stock height map and biome map as reference. Everything else should be logically generated." Done as a planet-wide map: coast kinds, mountain origins,
  all from causes. Rules, numbers, limits: `notes/kerbin.md`, "What stands where". `logs/procKerbin/planet{Coast,Mountains}.png`.
- **Climate simulated** (user's idea: snow and trees from humidity, trees also from air density): `notes/kerbin.md`, "Climate". `logs/procKerbin/climate.png`, `map.png`, `shoreViews.png`. Tuned and tested on the real Earth.
- **Kerbin's middle latitudes are milder in the game** (user agreed): `MiniSystemAir.cfg`, checked on mini0, installed in the live game, not flown. Undo: delete it. krpcLab's pinned copy does not have it.
- **The ground generator now builds the coasts of the rules** (blended kinds, waves in metres from the simulated wind, sand from the simulated rivers, no hand shaping at the space center, which has strip islands and beaches, as the user wished): `notes/kerbin.md`, "Coast". `shoreMaps.png`, `shoreViews.png`, `map.png`,
  `spaceCenterShore.png`.
- **Rivers** (user: more than stock's, not "straight and geometric"): one planet-wide network, `tools/kerbin/rivers.py`, used by coast rules, deltas and ground. `rivers.png`, `riverMaps.png`, `riverViews.png`.
- In the game the space center still stands on a flat 15 km square: TPR's `MapDecalTangent` "KSC". It must go when our Kerbin goes in.
- **Next:** build the mountain kinds as samples and let `region.py` make them by rule too. Laythe waits ("Let's work on kerbin first").

## 2026-12-24: Kerbin is the next body -- built offline only, waiting for the user's verdict
- User: real-size mountains, stock's biome layout with every biome redone, "simple and innocent ... like a nursery" but not flat, "absolutely stunning gorgeous home", "recognizably stock kerbin". All quotes, method,
  numbers, weak spots: `notes/kerbin.md`. Tools: `tools/kerbin/`. Nothing in the game changed.
- Space center region (600 km): done, coast by rule since 2026-12-25. `logs/procKerbin/{map,sheet,stock_ours}.png`.
- Coast: the user wants every sort, spread over the planet, not crammed at the space center. Ten kinds, placed by rule, see above.
- User: Kerbin must not outshine Laythe and Eve, solved by making Laythe really alien, not by taming Kerbin (`notes/worlds.md`, Principles). The user wants Kerbin done before Laythe.
- Distant woods as a raised canopy (user's idea): works in the viewer (`canopy.png`), not tried in the game.
- Dense forests in Parallax: measured on kscale1, 3 to 5.5 ms a frame if trees turn flat at 800 m. The user plays at 4K output, 1080p inside (DLSS), and likes them.
- Later: test tiles for badlands, tundra and ice; then the whole planet; then the game (maps, terrain plugin with cliffs, textures, plants, canopy).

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

## 2026-12-23: erosion-like noise for Kerbin -- offline prototype, user has not judged it
- `notes/erosionNoise.md`; pictures in `logs/erosion/`. If the user likes it: Kerbin's eroded height map, then a PQSMod with the same plumbing as the Mun's.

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
- `verify.py` on mini0: 0 mismatches; `check.py` ALL OK. Live install and repo are identical (checked 2026-12-23).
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
1. User's verdict on the new Mun in game.
2. User's look at the clouds in game.
3. **CommNet: the live `saves/default` still has `DSNModifier = 1` (checked 2026-12-23); the design wants 0.02**, so ground stations reach 50x too far there. Game
   closed: `python3 tools/setDsn.py ~/KSP-Retooled/saves/default`. Never measured in flight.
4. krpcLab's farm runs the current x2.5 patch, but its notes still describe x0.2: `~/krpcLab/{README,CLAUDE}.md`,
   `~/krpcLab/{testInstances/README,kspSim/CLAUDE}.md`, `~/kspfarm/README.md`, `~/.claude/docs/ksp.md`. Its pinned copy lacks the plugin (no effect: no
   Scatterer there).
5. Laythe's and Duna's 3 km slopes are still below stock.

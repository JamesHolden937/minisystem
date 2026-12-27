# minisystem

KSP mod (Kopernicus/ModuleManager patches on TPR, plus a few small plugins) that makes the Kerbol system compact. Read `HANDOFF.md` first; rewrite it
last (`~/.claude/docs/handoff.md`). KSP rules: `~/.claude/docs/ksp.md`. File-by-file overview: `README.md`. Clouds, atmosphere, terrain, Parallax,
effects: `notes/visuals.md`, before touching any of them. Our own planets (procedural Mun, custom PQS, what each world should be; the Mun is in the game):
`notes/procPlanets.md`, which says which file covers what. Live weather (plugin; in kscale1, not in the live game): `notes/weather.md`.

This mod changes the game itself. It is not an autopilot, so the "cheaty" rule doesn't apply.

## Design (all factors in `tools/config.py`, each with its reason; `tools/layout.py` derives the orbits)
- **Size x2.5** (`SIZE`): TPR's `Scale = Quarter` does radius, GM, every SMA and Kerbol; surface gravity stays stock, atmosphere depth does not scale.
  `F`, `G`, `H` are relative to that base (`data/live/bodies_quarter.json`).
- **F = 0.02** planet SMA, **G = 1.2 F** Kerbol GM (`SUN_BOOST`: the lowest that keeps every planet pair dearer than unpatched), **H = 0.5** moon SMA
  (Mun 0.48). Kerbol looks twice stock size (`SUN_FACTOR`); `sunAU` x F keeps flare and flux stock.
- Result: Kerbin year 265,870 s, solar day 32,324 s (8.2 days a year), orbital speed round the Sun 16.1 km/s, Mun at 14.4 Mm.
- **Retrograde:** Eve, Duna, Jool, Eeloo; Mun, Laythe, Tylo, Pol. Eeloo goes with Jool: a retrograde Jool alone sweeps through Eeloo's SOI.
- **Tilts:** Moho 30, Eve 25, Dres 15, Duna 12, Jool 10, Eeloo 45, Kerbin 0 (`data/tilt.json`, `tools/tiltPlanes.py`); Laythe 28, Vall 18, Tylo 28, Pol 33
  (`MOON_TILT`: moon-to-moon hops dearer); Mun 20 and Ike 30, so that not every new moon is a total eclipse (now 25 % at Mun, 31 % at Ike).
- **Gilly and Minmus are near bodies** (`NEAR`): they orbit the Sun at Eve's / Kerbin's SMA and loop round the planet, at about the stock moon's dv.
- **Eeloo's mean anomaly 4.362**: Jool and Eeloo are in a 3:2 resonance on crossing orbits, so this phase sets their closest approach.
- **User's limits**, all enforced by `tools/check.py` (a row passes at slack >= 1): SOIs never overlap; every SOI reaches a body radius above the highest
  terrain; a moon stays within 0.95 of its parent's SOI (`MOON_MARGIN`); every body keeps low and high space for science. No manual
  `sphereOfInfluence`: size the orbit instead. Tightest now: Mun in Kerbin's SOI 1.03, Gilly's SOI floor 1.05, Dres-Jool 1.11.
- **CommNet:** antennas under 1 Mm unchanged, to 1 Gm x H, above x F. Ground stations need the save's `DSNModifier` = F, which no cfg can set:
  `tools/setDsn.py SAVE_DIR` with the game closed, for **every new save**.

## Facts the design rests on
- TPR deletes the stock bodies and re-adds them with explicit values in `FOR[Q_TPR]`, so every patch here runs in `LAST[MiniSystem]` or `FINAL` and writes
  absolute values (`%key`, never `*=` on a template-inherited key). TPR also adds a hidden body, TheMagicBoulder, orbiting Ike: left alone.
- Kopernicus templates use `meanAnomalyAtEpochD` (degrees); `%meanAnomalyAtEpoch` is silently ignored.
- Kopernicus takes luminosity from the home body's live SMA, so sunlight at Kerbin stays stock (from its source; not measured).
- Stock stores Kerbin's `rotationPeriod` as a solar day. The patch sets `solarRotationPeriod = false` and the sidereal period instead.
- `tidallyLocked` only spins prograde: retrograde locked moons get `false` and a negative `rotationPeriod`.
- A planet's SOI is a (m/M)^0.4, so it scales as F G^-0.4.
- The KSP wikis block bots. The game is the data source: `tools/dumpBodies.py [port] [out]` over kRPC.

## Generate, check, test
- Never edit a generated cfg (its first line names the generator). The hand-written ones are `HDSunflareCompat.cfg`, `MiniSystemWeather.cfg`, `MiniSystemCloudHaze.cfg` and
  `MiniSystemKerbinLandClass.cfg`.
- After a design change: `tools/genPatch.py`, `BASE=data/live/bodies_quarter.json tools/check.py`, then in game: dump and
  `BASE=data/live/bodies_quarter.json tools/verify.py DUMP` (exit 0 = every value as designed). Then update the delta-v map (`README.md`).
- When the live mod list or TPR changes, re-dump the base from a game **without** MiniSystem first.
- `dvAll.py`, `tiltPlanes.py` and `scaleTry.py` still read the pre-x2.5 dump, and `dvAll.py` knows neither retrograde nor near bodies: don't quote its
  absolute numbers. `minisystem.py`, `moonDv*.py`, `joolEeloo.py`, `planB.py`, `kerbinScale2.py`, `installKerbinScale2Test.py` and `cascadeTest.py`
  are early studies, not part of the pipeline.
- Our own planets: the Mun is in the mod (`procMun.py`, `reliefCheck.py`, `munpqs/`, `erosion/erosionNoise.h`; build, export and test: `notes/mun.md`, "In the game"). `stockMaps.py`,
  `oblateTylo.py` and the rest of `erosion/` are offline only.
- Farm instances (skill `kspfarm`; recipes in `tools/farm/`):
  - **kscale1** (kRPC 50220): the live game with this repo's MiniSystem linked in. Use it for anything visual.
  - **mini0** (50200): small and fast, for dumps and `verify.py`.
  - `live0` is an old copy at TPR `Scale = Stock`, and `kscale0` a 2x Kerbin test: neither matches the live game.
- Farm traps:
  - `kspfarm start` first syncs with the live game and may **rebuild** instances: only what the recipe holds survives (old folder once in `~/kspfarm/.prev/`).
  - Wait for `[EVE CloudsManager]: Loading body Kerbin` in `KSP.log` before loading a save, or the game shows no clouds. `kspfarm wait` never
    reports ready on kscale1: poll `kspfarm do kscale1 status`.
  - Never link a live-game folder into an instance: Scatterer writes its settings and cache through the link (copy the folder instead).
  - For before/after shots, pause the game (kRPC `krpc.paused`) and shoot off / on / off: moving cloud shadows change the ground more than most fixes do.

## Installed copies
- **Live game:** `~/KSP-Retooled/GameData/MiniSystem` is a *copy*. After a change, copy the cfgs, `Plugins/` and the changed `PluginData/` there with the game
  closed; `diff -r GameData/MiniSystem ~/KSP-Retooled/GameData/MiniSystem` must be empty. Saves from before each install are in `backups/`.
- **krpcLab's farm** has its own pinned copy (`~/krpcLab/testInstances/miniSystem.sh`; re-run it with the farm stopped, then verify). If the design there
  changes, update its notes too: `grep -rl MiniSystem ~/krpcLab ~/kspfarm/README.md ~/.claude/docs/ksp.md`.

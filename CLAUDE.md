# minisystem

KSP mod (Kopernicus/ModuleManager patches on TPR, plus a few small plugins) that makes the Kerbol system compact, with its own Kerbin, Mun and live weather.
It changes the game itself; it is not an autopilot, so the "cheaty" rule doesn't apply. Read `HANDOFF.md` first; rewrite it last (`~/.claude/docs/handoff.md`), and keep
it and this file lean: detail goes into `notes/`, finished work into `notes/journal.md`.

## Read before touching
| Topic | Doc |
|---|---|
| Files of the mod, install, delta-v page | `README.md` |
| Sizes, orbits, tilts, the user's limits, facts about TPR and Kopernicus | `notes/design.md` |
| Clouds of other bodies, atmosphere, terrain, Parallax, effects | `notes/visuals.md` |
| Kerbin's weather and clouds | `notes/weather.md`, "How it works now" |
| Grading, exposure, shadows, bounce light, waves to come | `notes/lighting.md` |
| Waves; the mods Natural Ocean and Natural Weather: tried, what to take from them | `notes/waves.md` |
| Our own ground close up: shader, pictures, grass, snow (test copy only) | `notes/ground.md`; against Parallax, work list: `notes/groundCompare.md` |
| Our own planets | `notes/procPlanets.md` (rules, which file covers what), `notes/kerbin.md`, `notes/mun.md`, `notes/worlds.md` |
| Test copies of the game | `notes/farm.md`, skill `kspfarm` |
| Open points, offers, what the user has not judged yet | `notes/open.md` |
| KSP in general | `~/.claude/docs/ksp.md` |

## Rules
- **Sizes:** small things real, large ones scaled with the planet; for land and weather alike.
- Never edit a generated cfg (its first line names the generator). Hand-written: `HDSunflareCompat.cfg`, `MiniSystemWeather.cfg`, `MiniSystemCloudHaze.cfg`, `MiniSystemKerbinLandClass.cfg`.
- **After a design change:** `tools/genPatch.py`, `BASE=data/live/bodies_quarter.json tools/check.py`, then in game: dump and `BASE=data/live/bodies_quarter.json tools/verify.py DUMP`
  (exit 0 = every value as designed). Then update the delta-v map (`README.md`).
- When the live mod list or TPR changes, re-dump the base from a game **without** MiniSystem first.
- Patches run in `LAST[MiniSystem]` or `FINAL` and write absolute values (why: `notes/design.md`).
- **Every new save** needs its ground-station range set: `tools/setDsn.py SAVE_DIR`, game closed.
- Never boot a game after a plugin's `build.sh` or `testDll.py` reports an error; never install a `TUNE=1` build in the live game.
- Judge looks in the game beside the last version, not by numbers alone.
- Early studies, and tools whose numbers are out of date: list in `notes/design.md`.

## Installed copies
- **Live game:** `~/KSP-Retooled/GameData/MiniSystem` is a *copy*. **Install there without asking the user first** (the user, 2026-12-31): once a change is built and tested, install it, then
  say what went in. With the game closed: back up to `backups/`, copy cfgs, `Plugins/` and the changed `PluginData/`; then `diff -r GameData/MiniSystem ~/KSP-Retooled/GameData/MiniSystem` must be empty.
- **krpcLab's farm** has its own pinned copy (`~/krpcLab/testInstances/miniSystem.sh`; re-run it with the farm stopped, then verify). If the design changes, update its notes too:
  `grep -rl MiniSystem ~/krpcLab ~/kspfarm/README.md ~/.claude/docs/ksp.md`.

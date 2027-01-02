# HANDOFF — read this first, rewrite it last

Only the current state and the next step. Docs by topic: `CLAUDE.md`. Finished work and its undo: `notes/journal.md`. Everything else open: `notes/open.md`.

## State (2027-01-01, late): first-flight findings fixed and installed, the user is testing
Installed and not yet judged in the live game: map view exposure, blue snow under cloud, mountain rock from afar (option C), weather (KSC cloud/rain, tower curtains,
heights per place), our own cloud accumulation (`tools/cloudAccum/`), tree colour B (picked by default). Undo: `backups/before-{map-eye,ground-c,weather-towers,trees}/`,
`backups/2027-01-01-before-cloudAccum`. `logs/firstflight/` has the screenshots and comparisons.
**Open:** upscaling x2 against x12 (`logs/firstflight/px/GpuSaver.cfg`, not installed); tower shape by height tried and not good enough (`tower_shape_by_height.patch`);
Natural Light's "Deep sky" nebulae (`deep = True`, asked, unanswered); equator much drier than climate.py since 681fa29; `godraysStepCount` error in the cloud material, cause unchecked.
**Talked about, not decided:** own cloud renderer (first: GPU time by part at 4K); replacing Parallax piece by piece.

## Before that (2026-12-31)
The user's plan: **finish Kerbin first, as proof of concept, then the other bodies.** Order: ground, then waves.

**Ground close up:** our own shader works (rock, meadow, thick grass, far grassland, snow), live since 2027-01-01. `notes/ground.md`.

**Snow line wanders** (2026-12-31, test copy only; `notes/ground.md`, "The snow line wanders"): pictures sent, the user's verdict open. They asked whether large white areas vanish from orbit: no, orbit and above 30 km draw the map unchanged.
**Installed 2026-12-31, not looked at by the user yet** (live game identical to the repo, `diff -r` empty): weather heights, fog and the fix for weather standing still (`notes/weather.md`, "Heights, fog, SPVE's storms"); the eye that opens in storms and at night (`notes/lighting.md`, "The eye").
**Installed 2026-12-31 (later), not looked at by the user yet:** billows roll by the wind, taller cumulus (`notes/weather.md`, "Rolling by the wind"). Pictures: `logs/weather/game/roll/compare2.png`. Undo: `backups/before-roll/MiniSystem`.
**Live Retooled:** was stripped to stock by a failed auto-update and put back at 1.13.1-alpha.10 (`notes/farm.md`, Traps). `/tmp` near full; the updater script still uses it. Old farm copies (with in-game saves): `~/kspfarm/.prev-before-stock-20261231`.
**Install without asking** once built and tested (the user, 2026-12-31; CLAUDE.md).

**Undo the last installs:** `backups/before-heights-eye/{MiniSystem,saves}`; before those, `notes/lighting.md`, "Lighting mods tried" (Natural Light), then "Installed" (Natural); `backups/before-weather-shapes/{MiniSystem,saves,GpuSaver}`.

**One ground, set by place** (2026-12-31, test copy only; `notes/ground.md`, "Settings, not kinds"): dry, wet, cold, badlands, chalk, sand as settings of the same pictures. Verdict open.
**Orbit snow like the close-up snow:** asked, then put aside for the ground. Unfinished in `git stash` (map and shader share the wander noise; last build failed on `int32_t`/`fmaxf` in `kerbinMap.h`, fix not applied).

**Ice sheets redone** (2026-12-31, test copy only; `notes/ground.md`, "The ice sheets", with what is open): white, wind ridges, blue ice, crevasses. Then the dull grey and shelf front fixed (2026-12-31; the front's stock 30 m floor fix is **installed live**, not re-pinned in krpcLab's farm). Verdict open; `logs/ground/ice/front_{north,south}.jpg` sent. 2027-01-01: sheer front with big teeth on the north coast **chosen by the user "for now"** and installed live (kerbinGround.dll).

## Next
0. The user's findings from testing (see State).
   **Highlands as Scottish moor with crags** (2027-01-01; `notes/ground.md`, "Upland moor"): pictures sent, the user's verdict open.
1. **Start here: `notes/groundCompare.md`** (ground against Parallax, every biome; ice done, next worst: highlands speckled from above). The user's verdict open.
2. The orbit snow (`git stash pop`; `Common.cginc`/`Ground.shader` have changed since, expect small conflicts).
3. The points under "Open" and "Not checked" in `notes/ground.md`, rock outcrops with collision (offered), then installing the ground.
4. Waves: proposed to start from Natural Ocean (CC BY 4.0) and cure its foam first; undecided (`notes/waves.md`). Natural Weather itself: not to be installed.

**To ask:** may the test copy (`~/KSP-RT`, `~/.local/share/ksp-prefix-rt`) be deleted, once the ground is done.

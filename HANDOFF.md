# HANDOFF — read this first, rewrite it last

Only the current state and the next step. Docs by topic: `CLAUDE.md`. Finished work and its undo: `notes/journal.md`. Everything else open: `notes/open.md`.

## State (2026-12-30)
The user's plan: **finish Kerbin first, as proof of concept, then the other bodies.** Order: ground, then waves.

**Ground close up:** our own shader works in the test copy `~/KSP-RT` (rock, meadow, thick grass, far grassland, snow), not live. `notes/ground.md`.

**Built, waiting for the user's OK to install** (game closed, backup first; independent of each other, all else live is identical to the repo):
- Weather: clouds at their own heights, fog, a fix for weather that stands still after loading: `MiniSystemWeather.cfg`, `Plugins/MiniSystemWeather.dll`, `PluginData/Weather/weather.{dll,bundle}`. `notes/weather.md`, "Heights, fog, SPVE's storms".
- The eye that opens in storms and at night: `MiniSystem-Natural.cfg`, `Plugins/MiniSystemLight.dll`. `notes/lighting.md`, "The eye".

**Undo the last installs:** `notes/lighting.md`, "Lighting mods tried" (Natural Light), then "Installed" (Natural); before those, `backups/before-weather-shapes/{MiniSystem,saves,GpuSaver}`.

## Next
1. The user's verdict on snow, edges and grassland (pictures sent), and their choice: rock outcrops with collision, or the 14 missing grounds.
2. The points under "Open" in `notes/ground.md`, then installing it.
3. Waves (`notes/lighting.md`).

**To ask:** may the test copy (`~/KSP-RT`, `~/.local/share/ksp-prefix-rt`) be deleted, once the ground is done.

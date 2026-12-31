# HANDOFF — read this first, rewrite it last

Only the current state and what is open. Which doc covers what: `CLAUDE.md`. What was asked, done, checked and left out for each piece of work, with its undo: `notes/journal.md`.

## State (2026-12-30)
Built, **not in the live game yet**: each cloud at its own height, rough storm walls, thicker fog, SPVE's storms out, a fix for weather that stands still after loading a save (`notes/weather.md`, "Heights, fog, SPVE's storms"). Install: `MiniSystemWeather.cfg`, `Plugins/MiniSystemWeather.dll`, `PluginData/Weather/weather.{dll,bundle}`; needs the user's OK, game closed. 
Also built, **not in the live game yet** (asked the user 2026-12-29): the eye that opens in storms and at night: `MiniSystem-Natural.cfg` and `Plugins/MiniSystemLight.dll` (`notes/lighting.md`, "The eye"). Independent of the weather build: install only what the user agreed to. Otherwise live copy and repo are identical.

| Area | State | Detail |
|---|---|---|
| Kerbin's weather: storms, cover, cirrus | installed 2026-12-27, not started there since; GpuSaver x16 -> x12 | `notes/weather.md` |
| Kerbin's ground, woods, sea ice, orbit map, space center | installed | `notes/kerbin.md` |
| The Mun, fourth version, mesh level 12 | installed; rocks at level 12 not seen yet | `notes/mun.md` |
| Clouds and dust of the other bodies, horizon clouds | installed | `notes/visuals.md` |
| Lighting: TUFX look Natural | installed 2026-12-29, the user's pick | `notes/lighting.md` |
| Natural Light + Keystone, PlanetShine out | installed 2026-12-29, live game not started since | `notes/lighting.md` |
| Orbits, sizes, delta-v page | installed, `verify.py` clean on 2026-12-22 | `notes/design.md` |
| Ground close up: own shader, own pictures, thick grass | rock, meadow, far grassland and snow work in the test copy `~/KSP-RT` (`tools/ground/game/`), not in the live game; 14 kinds missing | `notes/ground.md` |
| What each world should be | under discussion, nothing built | `notes/worlds.md` |

**Undo the last install (Natural Light):** `notes/lighting.md`, Lighting mods tried. **The one before (Natural):** same file, Installed. **Before that:** `backups/before-weather-shapes/{MiniSystem,saves,GpuSaver}` over the live folders. Earlier ones: named in the journal.

## Next
**The user's plan (2026-12-30): finish Kerbin first, as proof of concept, then the other bodies.** Ground first: rock and meadow passed the test in the copy; the rock got large structure, then snow by slope and channels, a soft border of grass and rock, and grassland with relief (`notes/ground.md`); the user's verdict on these three is open; asked 2026-12-30: real outcrops with collision next, or the other 14 grounds (`notes/ground.md`), then what was not checked there, then installing. Then waves.
**To ask:** may `~/KSP-RT` and `~/.local/share/ksp-prefix-rt` (test copy) be deleted; needed until the ground is done. The user's look at Natural Light in the live game.
Lighting: install the eye if the user agrees; then waves. Contact shadows and bounce light are tried and dropped. Also: the user's look at the new weather in the live game. The first start makes 8 days of weather (4 s).

## Open, in order
1. **Weather, not checked:** 4K; snow against the new cover. Earth's satellite pictures to compare with (the user's idea): wvs.earthdata.nasa.gov needs the user's OK in the app's browser.
   Known: a little more overcast than Blackrack's map; rain on land a third above our climate. Possible, all nearly free: wind on craft (with a switch), a weather readout and forecast, waves by wind, lightning at the simulated rate, wind sound; dearer: a middle cloud layer, lying snow, desert dust.
2. **CommNet:** the live `saves/default` still has `DSNModifier = 1` (checked 2026-12-27; the design wants 0.02, the user has the command): `python3 tools/setDsn.py ~/KSP-Retooled/saves/default`, game closed. Never measured in flight.
3. **The user's verdict** on the woods, sea ice, space center's place, title screen and night side of Kerbin; on the new Mun; on the clouds of the other bodies.
4. **Kerbin:** its own list in the journal, "our own Kerbin is in the game", "Open, in order" (other launch sites, badlands, mountains, rivers' ends).
5. **Offered, no answer:** climate features within biomes; small craters on the Mun; cost of our Parallax additions in flight; smoother canopy beyond 2 to 3 km; the shimmer cure for sea ice; other bodies' relief that shows twice from orbit; matt ground for more moons; Vall with Eeloo's cracks; a giant volcano on Duna.
6. krpcLab's notes still describe the x0.2 design (files: `grep -rl MiniSystem ~/krpcLab ~/kspfarm/README.md ~/.claude/docs/ksp.md`).
7. Laythe's and Duna's 3 km slopes are below stock's.

## Traps
Weather: end of `notes/weather.md`. Kerbin: end of `notes/kerbin.md`. Test copies of the game: `notes/farm.md`.

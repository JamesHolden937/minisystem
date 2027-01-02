# Open, and waiting for the user

What is next stands in `HANDOFF.md`. Here is the rest: points that belong to no work in progress. Take a line out when it is done, or when the user says no.

## Installed in the live game, not looked at there yet
- Kerbin's weather (storms, cover, cirrus; GpuSaver x16 -> x12), 2026-12-27.
- Natural Light + Keystone, PlanetShine out, 2026-12-29.
- Weather heights, fog, the fix for weather standing still; the eye that opens in storms and at night, 2026-12-31.
- The Mun's rocks at mesh level 12.

## From the first flight (2027-01-01), installed, not judged
- Map view exposure, blue snow under cloud, rock from afar (C), rain in spells, towers, cloud accumulation, tree tint B (picked for them; A and C offered).
- To look at: orbit and map colours of the trees, single trees to canopy in flight; lightning, towers and map view with `cloudAccum`.
- Unanswered: nebulae off? upscaling x2? narrower small towers?
- Equator land far drier than climate.py (510 against 3873 mm).
- `godraysStepCount` error from EVE's `UpdateShaderParams` (which we patch); cause not checked.
- Ideas talked about: own cloud renderer (near raymarched, middle a panorama updated in slices, far flat; Blackrack already caches light and reprojects; first measure GPU time of distant cloud). Replacing Parallax: not a goal, piece by piece where it limits. Another render pipeline: would break about everything.

## The user's verdict is missing
- Woods, sea ice, the space center's place, title screen and night side of Kerbin; the new Mun; the clouds of the other bodies.

## To do
1. **CommNet:** the live `saves/default` still has `DSNModifier = 1` (checked 2026-12-27; the design wants 0.02, the user has the command): `python3 tools/setDsn.py ~/KSP-Retooled/saves/default`, game closed. Never measured in flight.
2. **Weather, not checked:** 4K; snow against the new cover; Earth's satellite pictures to compare with (the user's idea): wvs.earthdata.nasa.gov needs the user's OK in the app's browser.
   Known: a little more overcast than Blackrack's map; rain on land a third above our climate.
3. **Kerbin:** its own list in the journal, "our own Kerbin is in the game", "Open, in order" (other launch sites, badlands, mountains, rivers' ends).
4. krpcLab's notes still describe the x0.2 design (files: `grep -rl MiniSystem ~/krpcLab ~/kspfarm/README.md ~/.claude/docs/ksp.md`).
5. Laythe's and Duna's 3 km slopes are below stock's.

## Offered, no answer
- **Weather, nearly free:** wind on craft (with a switch), a readout and forecast, waves by wind, lightning at the simulated rate, wind sound. Dearer: a middle cloud layer, lying snow, desert dust. How Natural Weather does several of these: `notes/waves.md`.
- **Kerbin:** climate features within biomes; smoother canopy beyond 2 to 3 km; the shimmer cure for sea ice; cost of our Parallax additions in flight.
- **Other bodies:** small craters on the Mun; relief that shows twice from orbit; matt ground for more moons; Vall with Eeloo's cracks; a giant volcano on Duna. What each world should be: `notes/worlds.md`, under discussion.

# Lighting: the picture's grading (TUFX), shadows, ambient light

Asked 2026-12-29: how close to a modern AAA title without overloading the card. Three finished looks in `tools/lighting/profiles/`; **Natural picked by the user and installed 2026-12-29**. Tested in the live game at 4K (Heavy Shuttle).

## What was found
- **The washed-out look is the grading of the TUFX profile Vision** (`JSIE-Vision/TUFX`), not missing HDR: `hdr = True` alone changes nothing at the beach. Scatterer has already pressed the scene into 0..1 (`scatteringTonemapper = 2`), Vision's ACES curve on top stops white at 222 of 255; without a curve clouds reach 251.
- **Vision's automatic exposure never adapts:** limits 2^1 to 2^4.5 lie above every brightness this game has, so it is a fixed 0.7. Daytime storm (Sun about 28 degrees at the pad, 40 on the shore): 26 to 58 % of the picture black; after sunset all of it.
- **Distant hill shadows are there already** (Kopernicus: `ShadowRangeCap` 50000, 4 cascades). Scatterer's `terrainShadows` changed under 1 % of the ground's pixels, 0.1 to 0.3 ms: left off.
- **Deferred's `ambientBrightness`** stays at 0.9: raising it whitens beaches (`kerbin.md`), and exposure lifts shade without it.
- Cost of Natural against Vision: +0.2 ms at the pad (13.2 and 13.1, three pairs, noise as large), 0.1 in orbit; +90 MB. No depth of field in ours.

## The looks (`tools/lighting/ab.py`, `LOOKS`)
- **Natural**: custom curve with a soft shoulder, exposure 1x in daylight up to 3.2x in the dark, light bloom. Recommended. **Filmic**: ACES, flatter. **Cinematic**: warmer, more contrast, vignette, up to 2.8x.
- Exposure is measured on the brightest 35 to 3 % (`Filtering 65,97`): with 30 to 90 a planet against black space burns out.
- Checked: beach under bright cloud (sand not clipped: 0.5 % of the picture white, cloud), snow, mountains, forest, storm, launch, orbit, craft against space, night, map view; live exposure gives the same picture as the paused shots.
- Also with Natural installed: main menu, space center scene, tracking station, flight.
- **Not checked:** inside view, other planets, docking lights, long flights. The sand's darkening (`Shown()`) was made for no tone curve; it could be given back in part.

## Installed
`GameData/MiniSystem/MiniSystem-Natural.cfg` (copy of the profile), named in `GameData/TUFX/TUFX.cfg` and in `TUFXGameSettings` of `saves/default` (persistent and quicksave; these files have CRLF line ends, keep them). The editor keeps `Default-Editor`. Undo: `backups/before-natural/` (`saves-default` only if not played since; else set the names back to `Vision`).

## Test tools (`tools/lighting/`)
`lightLab.py on`, `boot`, `start.py` (throwaway save, shuttle on the pad), `run.sh OUT "VIEW:SUN[:pitch=..]" LOOK..`, `padScenes.py`, `report.py`, `lightLab.py off` (stops the game, compares GameData with the backup). `LightProbe.cs`: build line in `LightProbe.cs`'s head.
- Pause and use `fixed=1`: a paused game never adapts its exposure. After a teleport set `FlightCamera.fetch.FoRlerp` to 1, or the camera looks elsewhere.
- DistantObject deletes its empty folder `AddOns/DistantObject` in saves when the game loads: harmless.

## Next
**First: ambient light by weather** (tried by hand 2026-12-29, morning storm at the pad, Sun 20 degrees, Deferred's `deferredAmbientBrightness` 0.9 / 1.5 / 2.2: median 39 / 50 / 53, grass and craft readable and coloured, sky unchanged). It is one global shader number, so it costs no GPU time; a small plugin raises it under thick cloud only and leaves 0.9 in sunshine, so beaches stay as they are. Not built. To settle: level by cloud cover, beach under bright cloud, night.
Bounce light plugin (screen space, from Deferred's G-buffer; after the Sun's light, before haze and clouds), then waves: wind-driven sea, lasting foam, breaking surf on one beach first. Ground variation. Models: the user, later.
- Seen on the way: it rained at the space center in every shot over some 23 days of game time. Perhaps the standing-still weather whose fix is built and not installed; not looked into.

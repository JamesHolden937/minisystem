# Lighting: the picture's grading (TUFX), shadows, ambient light

Asked 2026-12-29: how close to a modern AAA title without overloading the card. Three finished looks in `tools/lighting/profiles/`; **none installed, the user picks**. Tested in the live game at 4K (Heavy Shuttle), then everything taken out again.

## What was found
- **The washed-out look is the grading of the TUFX profile Vision** (`JSIE-Vision/TUFX`), not missing HDR: `hdr = True` alone changes nothing at the beach. Scatterer has already pressed the scene into 0..1 (`scatteringTonemapper = 2`), Vision's ACES curve on top stops white at 222 of 255; without a curve clouds reach 251.
- **Vision's automatic exposure never adapts:** limits 2^1 to 2^4.5 lie above every brightness this game has, so it is a fixed 0.7. Midday storm at the pad: 26 to 58 % of the picture black; after sunset all of it.
- **Distant hill shadows are there already** (Kopernicus: `ShadowRangeCap` 50000, 4 cascades). Scatterer's `terrainShadows` changed under 1 % of the ground's pixels, 0.1 to 0.3 ms: left off.
- **Deferred's `ambientBrightness`** stays at 0.9: raising it whitens beaches (`kerbin.md`), and exposure lifts shade without it.
- Cost of Natural against Vision: +0.2 ms at the pad (13.2 and 13.1, three pairs, noise as large), 0.1 in orbit; +90 MB. No depth of field in ours.

## The looks (`tools/lighting/ab.py`, `LOOKS`)
- **Natural**: custom curve with a soft shoulder, exposure 1x in daylight up to 3.2x in the dark, light bloom. Recommended. **Filmic**: ACES, flatter. **Cinematic**: warmer, more contrast, vignette, up to 2.8x.
- Exposure is measured on the brightest 35 to 3 % (`Filtering 65,97`): with 30 to 90 a planet against black space burns out.
- Checked: beach under bright cloud (sand not clipped: 0.5 % of the picture white, cloud), snow, mountains, forest, storm, launch, orbit, craft against space, night, map view; live exposure gives the same picture as the paused shots.
- **Not checked:** inside view, space center scene, tracking station, other planets, docking lights, long flights. The sand's darkening (`Shown()`) was made for no tone curve; it could be given back in part.

## Install (user's OK, game closed)
Copy the chosen cfg into `GameData/MiniSystem/`, then put its name (`MiniSystem-Natural`) into `GameData/TUFX/TUFX.cfg` and into the `TUFXGameSettings` of the save's `persistent.sfs` and `quicksave.sfs`; the editor keeps its own. Undo: `backups/before-lighting/`.

## Test tools (`tools/lighting/`)
`lightLab.py on`, `boot`, `start.py` (throwaway save, shuttle on the pad), `run.sh OUT "VIEW:SUN[:pitch=..]" LOOK..`, `padScenes.py`, `report.py`, `lightLab.py off` (stops the game, compares GameData with the backup). `LightProbe.cs`: build line in `LightProbe.cs`'s head.
- Pause and use `fixed=1`: a paused game never adapts its exposure. After a teleport set `FlightCamera.fetch.FoRlerp` to 1, or the camera looks elsewhere.
- DistantObject deletes its empty folder `AddOns/DistantObject` in saves when the game loads: harmless.

## Next
Bounce light plugin (screen space, from Deferred's G-buffer; after the Sun's light, before haze and clouds), then waves: wind-driven sea, lasting foam, breaking surf on one beach first. Ground variation. Models: the user, later.
- Seen on the way: it rained at the space center in every shot over some 23 days of game time. Perhaps the standing-still weather whose fix is built and not installed; not looked into.

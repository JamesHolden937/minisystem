# The ground close up: our own shader instead of Parallax's (planned for Kerbin first)

Asked 2026-12-30: "finish kerbin first, throughly, as a proof of concept"; better ground close up; "a completely procedural high quality shader"; "should we make ground where there is grass scatter brown instead of green?" **So far only a test scene (`tools/ground/`), nothing in the game.**

## What Parallax does today (its shader source on GitHub, "All Rights Reserved": read, never copy)
- Four grounds, chosen by height and slope only: low (sand, to 7 m with our settings), mid (grass, to 2500-3500 m), high (rubble), steep. No biome, no mask. A desert at 300 m is the grass picture in yellow.
- Colour comes from the mesh, a point every 38 m. Pictures double in size with distance (17 m wide at 3 m, 270 m at 70 m), nothing hides repeats. Real bumps fade out by 30 m. No motion vectors (ours: `tools/planetMotion/`).
- Grass: 5 m patches of a few large blades, 0.025 and 0.015 patches a m2: a handful of blades a m2, to 320 and 400 m. No loose stones on Kerbin.

## Decided by the test: small things from pictures we make ourselves, large ones live
`make.cpp` makes the pictures by sums alone (no photographs, no licence): **rock** (4 m tile: broken faces at four sizes, cracks, lichen), **meadow** (2 m: soil crumbs, pebbles, 15,000 dead stems laid one on another). 2 x 2048 pictures a ground, 11 MB each kind compressed, 7 s for both.
`Ground.cginc`: laid out in hexagons, each from another place of the picture, so nothing repeats (Mikkelsen 2022); beds of the cliffs, worn and broken stretches, patches of 4 to 200 m by live noise.
- **All live** (`LIVE`) works, but looks worse (rock as if made of scales, meadow blotchy) and costs more once the ground is bent: every point of the bent mesh works out the whole noise again.
- **ms a frame**, 1920 x 1080 (what the game renders at 4K with DLSS 50 %), RTX 5070 Ti, OpenGL in Unity 2019.4, whole frame of the scene; an empty shader takes .53. Bumps reach 125 m, Parallax's 30 m:

  | | Parallax | Parallax, its light variant | ours, pictures | ours, live |
  |---|---|---|---|---|
  | meadow, 1.7 m / 30 m up | 1.90 / 1.78 | 1.61 / 1.53 | 1.62 / 1.46 | 1.99 / 1.60 |
  | cliff, 1.7 m / 30 m up | 1.91 / 1.97 | - / 1.66 | 2.23 / 2.38 | 5.26 / 5.68 |
  | the same without bumps, meadow | 1.78 / 1.78 | 1.53 / 1.53 | .76 / .65 | .84 / .63 |
  | meadow with its grass | 2.25 / 2.11 | 1.98 / 1.87 | 3.10 / 2.94 (our thick grass) | - |

  More than half of what the bumps cost is the shadow pass, which must be bent too (without it the ground lies in the shadow of its flat mesh). To save there: coarser bumps in the shadow pass.
- **Brown under grass: yes, with thick grass.** With grass as sparse as the game's it is a field of dirt with tufts. With ours (220 blades a m2 to 12 m, 80 wider ones to 60 m, 15 to 160 m) it gives the grass its depth. The brown must fade between 12 and 55 m into the average of blades and gaps, or a brown disc surrounds the craft from 30 m up.

## In the game: tried in the test copy, 2026-12-30 (`tools/ground/game/`)
Rock, meadow and thick grass in `~/KSP-RT`, real light, 4K with DLSS 50 %. **Works, costs nothing measurable; not in the live game.**
- **How:** `MiniSystemGround.dll` puts `Ground.shader` on Parallax's tiles (Kerbin, in flight, camera under 30 km; else Parallax's material is back) and leaves out Parallax's two grasses. Parallax still cuts the tiles and draws its other plants. Where grass may stand comes from `KerbinPlants`, in the mesh colour's alpha. `Tiles.compute` sows tufts to 200 m, thinning out from 120 m. Patterns stay exact far from the origin: whole cells and rest are worked out in doubles.
- **GPU ms a frame, whole game, today / ours:** meadow 11.4 / 11.6; meadow from 30 m 10.6 / 10.3; cliff 9.5 / 9.7; cliff from 30 m 9.8 / 10.2; space center in a storm 10.4 / 10.4. From `nvidia-smi` load x frame time: differences under .5 mean nothing. Graphics memory the same (Parallax's pictures are still loaded).
- **Checked by eye:** near, 30 m, 300 m, 28 km (no visible change-over), storm, edge of the space center, camera at 8 m/s (no smearing), a small craft standing on meadow and lying on rock, a kerbal lying on the meadow (none sinks or floats: ground stays flat under the 16 lowest parts).
- **Brightness** within about 10 % of today's (meadow close up 15 to 20 % darker: brown between the blades), so orbit map and canopy still fit.
- **Not checked:** a rover driving, a kerbal walking, wind (grass stands still), sunrise and sunset, the reflection probe, a long flight, other mods' cameras, boot on the live game's settings.
- **Looks unfinished:** everywhere but rock and meadow the ground is plain map colour (desert, sand, snow): the other 14 kinds. Pictures are drawn out into hairs in places on steep rock close up.

### Large structure of the rock (2026-12-30, asked: "Our rock seems to lack large scale structure")
Before: the 4 m picture enlarged 11 and 121 times, so every size showed the same lumps, and beds of at most 5 m. Now:
- **A picture of its own for cliffs** (`make.cpp`, `cliff()`): 64 m wide, 3 cm a point; buttresses, chimneys (at most 2 m deep, deeper ones were black holes), beds broken by faults, joints, slabs in three leaning sets, rubble on ledges, stains below them. Drawn at twice the size and averaged, or its edges are stair steps. Far off it lies on itself 6 times as large; within 3 m the rock's grain comes once more at a 7th of its size.
- **Channels by live sums** (`Gully`): waves across the slope, 204, 68 and 19 m apart, smaller ones run into larger; stains 3 m apart. Each size goes before it gets narrower than some 11 pixels, or mountains look combed. Great beds 27 and 8 m thick, here and there.
- **Only drawn, hardly raised:** mesh bent by a 5th of the picture's height at most, and only its forms over 2.5 m (`Least`): steeper steps gave saw teeth and hairs, and feet and wheels stand on the game's flat ground anyway. So outlines are still smooth: that needs real rocks with collision (offered, 3 to 20 m, not built).
- **A fault cured:** `pack.py` gave the up-down slope of all our pictures the wrong sign (row 0 of a picture is the top, v = 0 the bottom), so ledges were lit upside down.
- **GPU ms a frame, today / ours, three turns:** eye level 9.6 / 10.5; 7 m up 10.0 / 11.0; 30 m 10.3 / 10.6; wall at 300 m 11.3 / 11.2; at 1.2 km 11.1 / 10.4; valley 12.9 / 12.6. So about .9 ms close to rock, nothing further off. Pictures on disk 19 -> 28 MB.
- **Brightness** (green) against today's: within 13 % in eight of nine views, a little warmer; 7 m up a slope in slanting light 40 % darker.
- **Checked by eye:** nine views (`rock_{close,medium,mountain}.jpg`: today, before, new), camera at 30 m/s along a wall (no smearing), small craft lying on rock. Not checked again: storm, 28 km, a kerbal's feet on rock (camera stood below the slope).
- Finding walls to look at: `find.py LAT LON KM`; three versions side by side: `sheet3.sh`.

### Snow, edge of grass and rock, grassland (2026-12-30, asked: "why did it revert to the old, altitude cutoff? Also the grass looks a little flat, and the cut from grass to rock seems unnatural")
- **Why the snow line was back:** the map turns white at one height (`kerbinMap.h`: 2900 m as plants feel it, some noise), and snow on rock had been tied to that white alone.
- **Snow now** (`Ground.shader`, `snow`): height above the local snow line, less steepness, plus depth of the channels, ledges and patches. Steep faces and ribs stay bare above the line; below it snow reaches down the channels, thinning out. Local snow and tree lines come from the map file: `lines.py` -> `lines.png` (r, g; 16 m a step). Flat white ground (polar ice) stays whole. Near snow is held to .8-.9, or it burns out; from 4 to 20 km it goes over to the map's brighter white.
- **Edge of grass and rock:** one number for "how rocky" (`Rocky`, `Bare`), shared by ground, bumps and sown tufts; it wanders by some 15 deg of slope in patches, rock stands out on ribs, turf climbs in channels and on ledges up to 900 m above the tree line, thin stony turf between.
- **Grassland where no blades stand:** a picture of its own (`turf()`: 32 m, tussocks, hollows, dry, lush and bare spots), again 7 times as large further off, at .6 of its strength (at full strength it looks like crumpled leather); weak channels on slopes. Tufts differ more in size and colour, darker at the foot.
- **Patterns stand on a fixed net** (5 deg) and are looked up anew on every descent below 30 km: before, they hung on where a flight had come in, so channels and snow of a mountain changed between flights. Checked: same rock reached from two sides, same picture. They still jump every 90 km or more in low flight.
- **GPU ms a frame, today / ours (mean of three turns):** meadow 12.2 / 12.5; from 30 m 11.4 / 11.3; from 300 m 10.9 / 11.1; rock at eye level 10.3 / 11.3; 7 m up 10.8 / 11.7; snow 12.4 / 13.2; valley 12.9 / 12.8; 12 km view 13.1 / 13.0. **Frames a second fall more than that in mountains:** 80 -> 73, 75 -> 69, 68 -> 62, 70 -> 65, 72 -> 63 at 12 km; the card is then only 76 to 90 % busy, so something else waits; cause not looked for. Pictures on disk 28 -> 39 MB.
- **Brightness** (green) against today's: far views 1.03 to 1.17 (snow), 300 m 1.0, storm 1.0, 30 m .86, meadow at eye level .72 with clouds moving between the shots.
- **Checked by eye:** `snow_grass_far.jpg`, `grass_near.jpg`, close to snow, polar ice, storm, border of grass and rock from 60 m, 30 m/s past snow (no smearing). Not checked: 28 km, craft and kerbals on the new turf, flowers half hidden by it from 30 m.

Traps:
- `Graphics.DrawMeshInstancedIndirect` took **9 ms** for 6,000 tufts, whatever was in them (about 1.4 us each, even with every vertex thrown away); the same through `DrawProceduralIndirect` and a buffer of corners .9 ms, in one draw or many. Cause not known.
- The Deferred mod adds the sky's light itself: a shader that adds its own (`_Sky` = 1) glows in storms and at night.
- A picture laid flat on a steep bump is drawn out into hairs: it is laid on again from the bump's own side (`side` in the fragment).
- Shader values not declared in `Properties` are lost when the bundle is reloaded in the running game: black ground.
- Pictures of today's ground taken just after the switch, or with the camera far from the craft, can show coarse blocks: sharp textures come back seconds later. Not a fault of the live game.
- The test craft must be let go about 2.7 m up (`kerbal.py`); crashes kill the test save's pilots, and then nothing can be launched.

Use: `OUT=~/KSP-RT/GameData/MiniSystem TUNE=1 ./build.sh`, `try.py boot`, `try.py start`, `try.py shoot m2 r30 -- now ours`, `try.py time ..`, `find.py`, `kerbal.py start`, `kerbal.py [pod] m|r`, `move.py m2 8`. At most four views a command. Without `TUNE=1` the plugin has no test commands.

## Grounds Kerbin needs: 16, two made (checked against `kerbinMap.h`, `look()`, 2026-12-30) [P]
| Ground | Where | Recipe |
|---|---|---|
| **meadow**, **grey rock** | grassland, highlands; steep ground | made |
| dry grass | savanna, desert edges | meadow, more straw and soil |
| moss and lichen | tundra, moor, near the tree line | meadow's stems and lichen |
| leaves; needles | under oaks; under pines | meadow's pieces in other shapes |
| soil and mud | river banks, deltas, bare spots | meadow's base, cracks |
| red banded rock; pale limestone | badlands; chalk and shore cliffs | rock, other colours and beds |
| scree; pebbles; stony desert | under cliffs; cold shores, river beds; flat desert | new, one for all three: heaped stones |
| beach sand; desert sand | shores and shallow sea bed; dunes | new, one for both: ripples |
| snow; ice | above the snow line; polar caps | new |

16 are about 180 MB at 2048. The map knows dryness, wetness, snow, chalk, banks, woods; **it has no scree, pebbles or stony desert yet**. The space center's lawns have a Parallax shader of their own (`ParallaxKSCTerrain`): they must match our meadow.
Later, with mountains of different origin (not built): dark volcanic rock.

## The test scene (`tools/ground/`; frozen: the shader goes on in `tools/ground/game/`)
`pack.py` (pictures) and `grass.py` (Parallax's grass models), the patches by `../kerbin/game/canopy/lab/patch.py hill 2.5 -78.3` and `side 28.24 -48.95`, Parallax's grass pictures by `LAB_DO=Pics.Run PICS="BUNDLE|name.dds,.." lab.sh`.
`shots.sh "m2 r30" pics+bumps+brown+thick now+grass` (`TIME=1`: frame times), options at the head of `Lab.cs`, `sheet.py` lays pictures side by side. 5 to 15 s a run; pictures in `logs/ground/` (not in git).
In the scene Parallax's shader gets no light from the sky: its black shade there is not the game's.
